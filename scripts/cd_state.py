#!/usr/bin/env python3
"""Decide what continuous deployment should do from git tags and PyPI state.

States are deliberate and reported separately:
- ``skip``: the version is already tagged and present on PyPI.
- ``publish``: neither tag nor PyPI files exist; run CI, build and publish.
- ``reconcile-tag``: PyPI has complete files but the tag is missing; create the
  missing tag without uploading again.
- ``fail``: partial, contradictory or unreadable state; never upload or tag.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from release_lib import (
    ReleaseError,
    _git,
    build_pr_title,
    check_versions_agree,
    parse_version,
)

PYPI_URL = "https://pypi.org/pypi/openfisca-morocco/json"
VERSION_LINE = re.compile(r'^version = "([^"]+)"$', re.MULTILINE)


class ReleaseStateError(RuntimeError):
    pass


def read_version(root: Path) -> str:
    match = VERSION_LINE.search((root / "pyproject.toml").read_text(encoding="utf-8"))
    if not match:
        raise ReleaseStateError("Cannot read version from pyproject.toml.")
    return match.group(1)


def fetch_pypi_files(url: str = PYPI_URL, version: str | None = None) -> list[dict]:
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            data = json.load(response)
    except (
        urllib.error.URLError,
        TimeoutError,
        json.JSONDecodeError,
        OSError,
    ) as error:
        raise ReleaseStateError(
            f"Cannot read PyPI JSON; refusing to publish blindly: {error}"
        ) from error
    releases = data.get("releases")
    if not isinstance(releases, dict):
        raise ReleaseStateError("PyPI JSON has no releases mapping.")
    if version is None:
        version = data.get("info", {}).get("version")
    files = releases.get(version)
    if version not in releases:
        return []
    if not isinstance(files, list) or not files:
        raise ReleaseStateError(f"Empty or malformed PyPI record for {version}.")
    return files


def files_complete(files: list[dict]) -> bool:
    names = [item.get("filename", "") for item in files if isinstance(item, dict)]
    has_wheel = any(name.endswith(".whl") for name in names)
    has_sdist = any(name.endswith(".tar.gz") for name in names)
    return has_wheel and has_sdist


def classify_state(
    version: str, tag_commit: str | None, files: list[dict]
) -> tuple[str, str]:
    has_tag = bool(tag_commit)
    has_files = bool(files)
    if has_files and (
        not files_complete(files)
        or any(
            not isinstance(item, dict)
            or item.get("yanked")
            or not item.get("filename", "").startswith(
                (f"openfisca_morocco-{version}-", f"openfisca_morocco-{version}.tar.gz")
            )
            for item in files
        )
    ):
        return (
            "fail",
            f"Incomplete, yanked or mismatched PyPI files for {version}; reconcile manually",
        )
    if has_tag and has_files:
        return (
            "skip",
            "already tagged and published on PyPI (not published by this run)",
        )
    if has_tag and not has_files:
        return (
            "fail",
            f"tag {version} exists but PyPI has no files for it; reconcile manually",
        )
    if has_files and not has_tag:
        return (
            "reconcile-tag",
            f"PyPI already has {version} but the git tag is missing; tag the release commit without re-uploading",
        )
    return "publish", f"{version} is untagged and has no files on PyPI"


def git_tag_commit(root: Path, version: str) -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{version}^{{commit}}"],
        cwd=root,
        check=False,
        text=True,
        capture_output=True,
    )
    return result.stdout.strip() or None if result.returncode == 0 else None


def release_commit(root: Path, version: str) -> str | None:
    result = subprocess.run(
        [
            "git",
            "log",
            "--first-parent",
            "--format=%H",
            "-S",
            f'version = "{version}"',
            "--",
            "pyproject.toml",
        ],
        cwd=root,
        check=False,
        text=True,
        capture_output=True,
    )
    commits = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not commits:
        return None
    return commits[0]


def merged_release(root: Path, version: str, commit: str) -> dict:
    repo = os.environ["GITHUB_REPOSITORY"]
    result = subprocess.run(
        ["gh", "api", f"repos/{repo}/commits/{commit}/pulls"],
        check=False,
        cwd=root,
        text=True,
        capture_output=True,
    )
    if result.returncode:
        raise ReleaseStateError("Could not verify associated GitHub pull requests.")
    for pr in json.loads(result.stdout):
        if (
            pr.get("merged_at")
            and pr.get("merge_commit_sha") == commit
            and pr["base"]["ref"] == "main"
            and pr["head"]["ref"] == "release/next"
            and (pr["head"].get("repo") or {}).get("full_name") == repo
            and pr["title"] == build_pr_title(version)
        ):
            return pr
    raise ReleaseStateError(f"No merged release PR for {version} at {commit}.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parent.parent
    )
    parser.add_argument("--version")
    parser.add_argument("--pypi-url", default=PYPI_URL)
    parser.add_argument("--github-output", action="store_true")
    args = parser.parse_args()
    try:
        version = args.version or read_version(args.root)
        parse_version(version)
        tag_commit = git_tag_commit(args.root, version)
        files = fetch_pypi_files(args.pypi_url, version)
        action, reason = classify_state(version, tag_commit, files)
        commit = release_commit(args.root, version)
        if not commit or (tag_commit and tag_commit != commit):
            raise ReleaseStateError(
                "Tag or history does not match the version-setting commit."
            )
        if action in {"publish", "reconcile-tag"}:
            if not version.startswith("0."):
                raise ReleaseStateError("Automation is limited to 0.x.")
            errors = check_versions_agree(args.root, version)
            if errors:
                raise ReleaseStateError("; ".join(errors))
            pr = merged_release(args.root, version, commit)
            if action == "publish":
                if _git(args.root, "rev-parse", "HEAD").strip() != commit:
                    raise ReleaseStateError(
                        "Retry the original release commit, not a later main push."
                    )
                from check_pr_fragments import check_body, validate_release

                body = pr.get("body") or ""
                fragments = validate_release(args.root, "HEAD^1", body)
                check_body(fragments, body)
    except (ReleaseStateError, ReleaseError, json.JSONDecodeError) as error:
        print(f"Release state failed: {error}", file=sys.stderr)
        return 1
    summary = {
        "skip": f"Release {version}: skipped - {reason}.",
        "publish": f"Release {version}: ready to publish - {reason}.",
        "reconcile-tag": f"Release {version}: partial state - {reason}.",
        "fail": f"Release {version}: failed - {reason}.",
    }[action]
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(f"## {summary}\n\n")
    if args.github_output and os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
            handle.write(f"action={action}\n")
            handle.write(f"version={version}\n")
            handle.write(f"reason={reason}\n")
            handle.write(f"release_commit={commit or ''}\n")
    if action == "fail":
        print(summary, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
