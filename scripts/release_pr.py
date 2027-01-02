#!/usr/bin/env python3
"""Prepare or refresh the single release pull request from changelog fragments.

Run from a clean checkout of ``main``: modifies the release files in place and
prints workflow outputs. With no fragments it is an explicit no-op. The PR is
created/updated by the pinned updater in ``.github/workflows/release-pr.yml``.
"""

from __future__ import annotations

import argparse
import os
import re
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cut_release
import release_lib

RELEASE_BRANCH = "release/next"


def prepare(
    root: Path,
    *,
    today: str | None = None,
    verify_issues: bool = False,
    repo: str | None = None,
    run_lock: bool = True,
    fetch_issue=None,
) -> dict:
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    current_match = re.search(r'^version = "([^"]+)"$', pyproject, re.MULTILINE)
    if not current_match:
        raise release_lib.ReleaseError("Could not read version from pyproject.toml.")
    current_version = current_match.group(1)
    release_lib.parse_version(current_version)
    fragments = release_lib.load_fragments(root)
    if not fragments:
        return {
            "noop": True,
            "current_version": current_version,
            "version": current_version,
            "bump": None,
            "branch": RELEASE_BRANCH,
            "title": "",
            "commit_message": "",
            "body": "",
            "issues": [],
            "limitations": [],
        }
    baseline = release_lib.inspect_baseline(root, current_version)
    impact = release_lib.effective_impact(fragments, baseline["changes"])
    new_version = release_lib.next_version(current_version, impact)
    issues = sorted({fragment.issue for fragment in fragments})
    if verify_issues:
        release_lib.verify_issue_numbers(issues, repo or "", fetch=fetch_issue)
    body = release_lib.build_pr_body(new_version, impact, fragments, baseline)
    count = cut_release.cut_release(
        new_version, root=root, today=today, run_lock=run_lock
    )
    disagreements = release_lib.check_versions_agree(root, new_version)
    if disagreements:
        raise release_lib.ReleaseError(
            "Release files disagree after cutting: " + "; ".join(disagreements)
        )
    return {
        "noop": False,
        "current_version": current_version,
        "version": new_version,
        "bump": impact,
        "branch": RELEASE_BRANCH,
        "title": release_lib.build_pr_title(new_version),
        "commit_message": f"chore(release): prepare {new_version}",
        "body": body,
        "issues": issues,
        "fragments": count,
        "baseline_tag": baseline["tag"],
        "limitations": baseline["limitations"],
    }


def write_github_output(meta: dict) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    if not target:
        raise release_lib.ReleaseError("GITHUB_OUTPUT is not set.")
    with open(target, "a", encoding="utf-8") as handle:
        for key in ("noop", "version", "bump", "branch", "title", "commit_message"):
            value = meta.get(key)
            if key == "noop":
                value = "true" if value else "false"
            handle.write(f"{key}={value or ''}\n")
        handle.write(f"issues={','.join(str(i) for i in meta.get('issues', []))}\n")
        body = meta.get("body") or ""
        delimiter = secrets.token_hex(24)
        handle.write(f"body<<{delimiter}\n{body}\n{delimiter}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare"], default="prepare", nargs="?")
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parent.parent
    )
    parser.add_argument("--today")
    parser.add_argument("--verify-issues", action="store_true")
    parser.add_argument("--github-output", action="store_true")
    parser.add_argument(
        "--run-lock", dest="run_lock", action="store_true", default=True
    )
    parser.add_argument("--no-lock", dest="run_lock", action="store_false")
    args = parser.parse_args()
    try:
        meta = prepare(
            args.root,
            today=args.today,
            verify_issues=args.verify_issues,
            repo=os.environ.get("GITHUB_REPOSITORY"),
            run_lock=args.run_lock,
        )
        if meta["noop"]:
            print("No release fragments in changelog.d/: nothing to prepare.")
        else:
            print(
                f"Prepared release {meta['version']} ({meta['bump']}) from "
                f"{meta['fragments']} fragment(s); baseline {meta['baseline_tag']}."
            )
            if meta["limitations"]:
                for limitation in meta["limitations"]:
                    print("Limitation: " + limitation)
        if args.github_output:
            write_github_output(meta)
    except (release_lib.ReleaseError, cut_release.CutReleaseError) as error:
        print(f"Release preparation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
