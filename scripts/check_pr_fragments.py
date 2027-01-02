#!/usr/bin/env python3
"""Validate pull request issue links and changelog fragments.

Called by ``.github/is-version-number-acceptable.sh``. Every PR body must link
at least one real issue with ``Closes #N`` or ``Refs #N`` (both are accepted).
Every changed fragment must be numbered by its linked issue, declare its impact
on the first line, keep ``Migration:`` instructions for breaking changes, and
be linked from the PR body. The body is read from the event JSON, not shell
interpolation.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import release_lib

LINK_GROUP = re.compile(
    r"\b(?:Refs|Closes)[ \t]+#([1-9][0-9]*)\b",
    re.IGNORECASE,
)


def body_refs(body: str) -> set[int]:
    visible = re.sub(
        r"<!--.*?-->|```.*?```|~~~.*?~~~|`[^`]*`", "", body, flags=re.DOTALL
    )
    return {int(value) for value in LINK_GROUP.findall(visible)}


def read_pr_body() -> str:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if event_path and Path(event_path).is_file():
        try:
            event = json.loads(Path(event_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise release_lib.ReleaseError(
                f"Cannot read GitHub event JSON: {error}"
            ) from error
        body = event.get("pull_request", {}).get("body")
        return body if isinstance(body, str) else ""
    return os.environ.get("PR_BODY", "")


def validate_fragments(paths: list[str], root: Path) -> list[release_lib.Fragment]:
    if not paths:
        raise release_lib.ReleaseError(
            "No changelog fragment was added or updated. Add changelog.d/<issue>.md."
        )
    fragments = []
    for raw in paths:
        path = root / raw
        if path.is_symlink() or not path.is_file():
            raise release_lib.ReleaseError(f"Changed fragment is missing: {raw}")
        fragments.append(
            release_lib.parse_fragment(path.read_text(encoding="utf-8"), path.name)
        )
    return fragments


def check_issue_link(body: str) -> set[int]:
    refs = body_refs(body)
    if not refs:
        raise release_lib.ReleaseError(
            "PR body must link an issue with Closes #N or Refs #N."
        )
    return refs


def check_body(fragments: list[release_lib.Fragment], body: str) -> None:
    refs = check_issue_link(body)
    missing = [f.issue for f in fragments if f.issue not in refs]
    if missing:
        wanted = ", ".join(f"Closes/Refs #{number}" for number in sorted(set(missing)))
        raise release_lib.ReleaseError(
            "PR body must link each contributing issue with Closes #N or Refs #N; "
            f"missing: {wanted}."
        )
    if any(
        f.bump == "breaking" for f in fragments
    ) and not release_lib.check_migration_in_body(body):
        raise release_lib.ReleaseError(
            "Breaking fragments require migration instructions under a "
            "Migration: heading in the PR body."
        )


def validate_release(root: Path, base: str, body: str) -> list[release_lib.Fragment]:
    from release_lib import _git

    files = _git(
        root, "ls-tree", "-r", "--name-only", base, "--", "changelog.d"
    ).splitlines()
    paths = [p for p in files if p.endswith(".md") and p != "changelog.d/README.md"]
    if not paths or release_lib.load_fragments(root):
        raise release_lib.ReleaseError(
            "A release must compile all pending fragments, with none left over."
        )
    fragments = [
        release_lib.parse_fragment(_git(root, "show", f"{base}:{p}"), Path(p).name)
        for p in paths
    ]
    changed = set(
        _git(root, "diff", "--name-only", "--no-renames", base, "HEAD").splitlines()
    )
    if changed != {*paths, "CHANGELOG.md", "CITATION.cff", "pyproject.toml", "uv.lock"}:
        raise release_lib.ReleaseError(
            "Release diff must contain only the consumed fragments and four release files."
        )
    import tomllib

    previous = tomllib.loads(_git(root, "show", f"{base}:pyproject.toml"))["project"][
        "version"
    ]
    baseline = release_lib.inspect_baseline(root, previous)
    impact = release_lib.effective_impact(fragments, baseline["changes"])
    version = release_lib.next_version(previous, impact)
    errors = release_lib.check_versions_agree(root, version)
    if errors:
        raise release_lib.ReleaseError("; ".join(errors))
    old = _git(root, "show", f"{base}:CHANGELOG.md")
    bullets = "\n".join(f.body for f in fragments)
    log = (root / "CHANGELOG.md").read_text()
    if (
        not re.fullmatch(
            rf"## {re.escape(version)} - \d{{4}}-\d{{2}}-\d{{2}}", log.splitlines()[0]
        )
        or log.partition("\n")[2] != f"\n{bullets}\n\n{old}"
    ):
        raise release_lib.ReleaseError(
            "CHANGELOG.md does not match the pending fragments."
        )
    if re.search(r"\bCloses\s+", body, re.IGNORECASE):
        raise release_lib.ReleaseError("Release PRs must use Refs, not Closes.")
    return fragments


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fragments", nargs="*")
    parser.add_argument("--check-body", action="store_true")
    parser.add_argument("--issue-only", action="store_true")
    parser.add_argument("--release-base")
    parser.add_argument("--verify-issues", action="store_true")
    args = parser.parse_args()
    try:
        body = read_pr_body() if args.check_body else ""
        if args.issue_only:
            refs = check_issue_link(body) if args.check_body else set()
            if args.verify_issues:
                release_lib.verify_issue_numbers(
                    sorted(refs), os.environ.get("GITHUB_REPOSITORY", "")
                )
            print("PR issue link valid.")
            return 0
        fragments = (
            validate_release(Path.cwd(), args.release_base, body)
            if args.release_base
            else validate_fragments(args.fragments, Path.cwd())
        )
        if args.check_body:
            check_body(fragments, body)
        if args.verify_issues:
            release_lib.verify_issue_numbers(
                [f.issue for f in fragments],
                os.environ.get("GITHUB_REPOSITORY", ""),
            )
    except release_lib.ReleaseError as error:
        print(f"::error::{error}", file=sys.stderr)
        return 2
    issues = ", ".join(f"#{f.issue} ({f.bump})" for f in fragments)
    print(f"Changelog fragments valid: {issues}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
