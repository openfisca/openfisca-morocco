#!/usr/bin/env python3
"""Cut a batched release by compiling changelog.d/ fragments and bumping version.

Usage:
    uv run python scripts/cut_release.py 0.26.0
"""

from __future__ import annotations

import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import release_lib

ROOT = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


class CutReleaseError(RuntimeError):
    """The release could not be cut from the current tree."""


def cut_release(
    new_version: str,
    *,
    root: Path = ROOT,
    today: str | None = None,
    run_lock: bool = True,
) -> int:
    if not SEMVER.match(new_version):
        raise CutReleaseError("Version must have the form X.Y.Z")
    changelog = root / "CHANGELOG.md"
    pyproject = root / "pyproject.toml"
    citation = root / "CITATION.cff"
    fragments = release_lib.load_fragments(root)
    if not fragments:
        raise CutReleaseError("No fragments found in changelog.d/.")

    bullets = [fragment.body for fragment in fragments]

    date = today or datetime.now(tz=UTC).date().isoformat()
    header = f"## {new_version} - {date}\n\n" + "\n".join(bullets) + "\n\n"
    changelog.write_text(
        header + changelog.read_text(encoding="utf-8"), encoding="utf-8"
    )

    pyproject_text = pyproject.read_text(encoding="utf-8")
    updated_pyproject, count = re.subn(
        r'^version = "[^"]+"',
        f'version = "{new_version}"',
        pyproject_text,
        count=1,
        flags=re.MULTILINE,
    )
    if count != 1:
        raise CutReleaseError("Could not locate version line in pyproject.toml.")
    pyproject.write_text(updated_pyproject, encoding="utf-8")

    if citation.is_file():
        citation_text = citation.read_text(encoding="utf-8")
        citation_text = re.sub(
            r"^version: .+$",
            f"version: {new_version}",
            citation_text,
            count=1,
            flags=re.MULTILINE,
        )
        citation_text = re.sub(
            r'^date-released: "[^"]+"$',
            f'date-released: "{date}"',
            citation_text,
            count=1,
            flags=re.MULTILINE,
        )
        citation.write_text(citation_text, encoding="utf-8")

    if run_lock:
        subprocess.run(["uv", "lock"], cwd=root, check=True)
    for fragment in fragments:
        (root / fragment.path).unlink()
    return len(fragments)


def main() -> int:
    if len(sys.argv) != 2 or not SEMVER.match(sys.argv[1]):
        print("Usage: uv run python scripts/cut_release.py <X.Y.Z>", file=sys.stderr)
        return 2
    try:
        count = cut_release(sys.argv[1])
    except (
        CutReleaseError,
        release_lib.ReleaseError,
        subprocess.CalledProcessError,
    ) as error:
        print(str(error), file=sys.stderr)
        return 1
    print(f"Prepared release {sys.argv[1]} from {count} changelog fragments.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
