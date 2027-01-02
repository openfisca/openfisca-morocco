"""Pure helpers for changelog fragments, release classification and PR bodies.

Release-relevant pull requests add ``changelog.d/<issue>.md``. The first line
must state the intended impact as an HTML comment so the change renders as a
normal Markdown bullet after compilation::

    <!-- bump: patch -->

    - **Category**: description (#123).

Breaking fragments also need ``## Migration:``. Legacy fragments
without a directive are rejected by classification rather than guessed.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

BUMP_ORDER = {"patch": 1, "minor": 2, "breaking": 3}
SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
DIRECTIVE = re.compile(r"^<!--\s*bump:\s*(patch|minor|breaking)\s*-->$")
MIGRATION_HEADING = re.compile(r"^##\s+Migration:\s*(.*)$", re.IGNORECASE)
ISSUE_FILE = re.compile(r"^([1-9][0-9]*)\.md$")


class ReleaseError(RuntimeError):
    """Invalid release input or state."""


@dataclass(frozen=True)
class Fragment:
    path: Path
    name: str
    issue: int
    bump: str
    migration: str | None
    body: str


def extract_migration(body: str) -> str:
    """Return the text under a ``## Migration:`` heading, if any."""
    lines = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL).splitlines()
    for index, line in enumerate(lines):
        match = MIGRATION_HEADING.match(line.strip())
        if not match:
            continue
        collected = []
        if match.group(1).strip():
            collected.append(match.group(1).strip())
        for following in lines[index + 1 :]:
            stripped = following.strip()
            if re.match(r"^#{1,6}\s+", stripped):
                break
            if stripped and not stripped.startswith("<!--"):
                collected.append(stripped)
            elif collected:
                break
        text = "\n".join(collected).strip()
        if text.lower() not in {"", "n/a", "none", "not applicable", "todo"}:
            return text
    return ""


def parse_fragment(text: str, name: str) -> Fragment:
    match = ISSUE_FILE.match(name)
    if not match:
        raise ReleaseError(
            f"{name}: fragment filename must be numbered by its linked issue "
            "(for example changelog.d/284.md)."
        )
    lines = text.splitlines()
    first = lines[0].strip() if lines else ""
    directive = DIRECTIVE.match(first)
    if not directive:
        raise ReleaseError(
            f"{name}: first line must be <!-- bump: patch|minor|breaking -->; "
            "legacy unclassified fragments are not guessed."
        )
    bump = directive.group(1)
    if any(DIRECTIVE.match(line.strip()) for line in lines[1:]):
        raise ReleaseError(f"{name}: duplicate bump directive.")
    body = "\n".join(lines[1:]).strip()
    if not re.match(r"[-*] +\S", body):
        raise ReleaseError(f"{name}: fragment needs a changelog bullet.")
    migration = extract_migration(body) or None
    if bump == "breaking" and not migration:
        raise ReleaseError(f"{name}: breaking fragments need a Migration: section.")
    return Fragment(
        path=Path("changelog.d") / name,
        name=name,
        issue=int(match.group(1)),
        bump=bump,
        migration=migration,
        body=body,
    )


def load_fragments(root: Path) -> list[Fragment]:
    directory = root / "changelog.d"
    if not directory.is_dir():
        return []
    files = sorted(p for p in directory.glob("*.md") if p.name.lower() != "readme.md")
    return [parse_fragment(p.read_text(encoding="utf-8"), p.name) for p in files]


def max_impact(fragments: list[Fragment]) -> str | None:
    if not fragments:
        return None
    return max((f.bump for f in fragments), key=lambda b: BUMP_ORDER[b])


def parse_version(version: str) -> tuple[int, int, int]:
    match = SEMVER.match(version)
    if not match:
        raise ReleaseError(f"Invalid semantic version: {version!r}")
    return tuple(int(part) for part in match.groups())


def next_version(current: str, impact: str) -> str:
    major, minor, patch = parse_version(current)
    if major != 0:
        raise ReleaseError("Automatic preparation is restricted to 0.x (#12).")
    if impact == "patch":
        return f"{major}.{minor}.{patch + 1}"
    if impact in {"minor", "breaking"}:
        return f"0.{minor + 1}.0"
    raise ReleaseError(f"Unknown impact: {impact!r}")


def render_bullet(fragment: Fragment) -> str:
    return fragment.body.strip()


def diff_surfaces(current: dict, baseline: dict) -> dict[str, dict[str, list[str]]]:
    if not isinstance(current, dict) or not isinstance(baseline, dict):
        raise ReleaseError("API snapshot must be a JSON object.")
    changes: dict[str, dict[str, list[str]]] = {}
    for key in ("variables", "parameters", "endpoints"):
        current_names = current.get(key)
        baseline_names = baseline.get(key)
        if not isinstance(current_names, list) or not isinstance(baseline_names, list):
            raise ReleaseError(f"API snapshot is missing list {key!r}.")
        added = sorted(set(current_names) - set(baseline_names))
        removed = sorted(set(baseline_names) - set(current_names))
        changes[key] = {"added": added, "removed": removed}
    changes["additions"] = sorted(
        {
            name
            for key in ("variables", "parameters", "endpoints")
            for name in changes[key]["added"]
        }
    )
    changes["removals"] = sorted(
        {
            name
            for key in ("variables", "parameters", "endpoints")
            for name in changes[key]["removed"]
        }
    )
    return changes


def effective_impact(fragments: list[Fragment], changes: dict) -> str:
    impact = max_impact(fragments)
    if impact is None:
        raise ReleaseError("No changelog fragments to classify.")
    if changes.get("removals"):
        if impact != "breaking":
            raise ReleaseError(
                "Public names were removed ("
                + ", ".join(changes["removals"][:10])
                + "); add a <!-- bump: breaking --> fragment with a migration note."
            )
    elif changes.get("additions") and impact == "patch":
        impact = "minor"
    return impact


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        check=False,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        raise ReleaseError(
            f"git {' '.join(args)} failed: {result.stderr.strip() or result.stdout.strip()}"
        )
    return result.stdout


def latest_release_tag(root: Path) -> str | None:
    output = _git(root, "tag", "--merged", "HEAD", "--list")
    tags = []
    for tag in output.splitlines():
        tag = tag.strip()
        if SEMVER.match(tag):
            tags.append((parse_version(tag), tag))
    if not tags:
        return None
    return max(tags)[1]


def runtime_surface(root: Path) -> dict:
    # Separate processes avoid sharing imported modules between revisions.
    probe = """
import json, pathlib, openfisca_morocco
from openfisca_morocco.api import CountryTaxBenefitSystem, create_app
assert pathlib.Path(openfisca_morocco.__file__).resolve().is_relative_to(pathlib.Path.cwd())
system = CountryTaxBenefitSystem()
print(json.dumps(dict(variables=sorted(system.variables),
    parameters=sorted(p.name for p in system.parameters.get_descendants()),
    endpoints=sorted(rule.rule for rule in create_app(system).url_map.iter_rules()))))
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", probe],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise ReleaseError(f"Cannot inspect the package API: {result.stderr}")
    return json.loads(result.stdout)


def inspect_baseline(root: Path, project_version: str) -> dict:
    """Compare actual model names and routes, not editable snapshot files."""
    tag = latest_release_tag(root)
    if tag is None:
        raise ReleaseError(
            "No released semantic-version git tag is available as a baseline."
        )
    if tag != project_version:
        raise ReleaseError(
            f"Latest released tag {tag} does not match base version {project_version}."
        )
    with tempfile.TemporaryDirectory() as directory:
        archive = Path(directory) / "baseline.zip"
        _git(
            root,
            "archive",
            "--format=zip",
            "-o",
            str(archive),
            f"refs/tags/{tag}",
            "openfisca_morocco",
        )
        with zipfile.ZipFile(archive) as package:
            package.extractall(directory)
        baseline = runtime_surface(Path(directory))
    changes = diff_surfaces(runtime_surface(root), baseline)
    return {
        "tag": tag,
        "changes": changes,
        "limitations": [
            "Name comparison does not check response fields, types, periods or calculation semantics."
        ],
    }


def verify_issue_numbers(issues: list[int], repo: str, fetch=None) -> None:
    """Ensure each linked number is a real issue (not a missing number or PR)."""
    if not repo:
        raise ReleaseError("GITHUB_REPOSITORY is required to verify linked issues.")
    if fetch is None:

        def fetch(number: int):
            result = subprocess.run(
                ["gh", "api", f"repos/{repo}/issues/{number}"],
                check=False,
                text=True,
                capture_output=True,
            )
            if result.returncode != 0:
                raise ReleaseError(
                    f"Linked issue #{number} could not be read: "
                    f"{result.stderr.strip() or result.stdout.strip()}"
                )
            return json.loads(result.stdout)

    for number in sorted(set(issues)):
        data = fetch(number)
        if not isinstance(data, dict) or data.get("number") != number:
            raise ReleaseError(f"Linked #{number} did not resolve to an issue.")
        if "pull_request" in data:
            raise ReleaseError(f"Linked #{number} is a pull request, not an issue.")


def build_pr_title(version: str) -> str:
    return f"[tier 3] chore(release): prepare {version}"


def build_pr_body(
    version: str,
    impact: str,
    fragments: list[Fragment],
    baseline: dict,
) -> str:
    issues = sorted({fragment.issue for fragment in fragments})
    refs = "\n".join(f"- Refs #{issue}" for issue in issues)
    bullets = "\n".join(f"- `{f.path}` ({f.bump})" for f in fragments)
    migrations = [f"- #{f.issue}: {f.migration}" for f in fragments if f.migration]
    if any(
        re.search(
            r"\b(?:close[sd]?|fix(?:es|ed)?|resolve[sd]?)\s*:?\s+(?:#|https://github.com/|[\w.-]+/)",
            note,
            re.IGNORECASE,
        )
        for note in migrations
    ):
        raise ReleaseError("Remove issue-closing keywords from migration instructions.")
    limitations = baseline.get("limitations", [])
    limitation_text = (
        "\n".join(f"- {item}" for item in limitations)
        if limitations
        else "- None recorded by the release baseline check."
    )
    changes = baseline.get("changes", {})
    additions = changes.get("additions", [])
    removals = changes.get("removals", [])
    migration_block = (
        "\n".join(migrations)
        if migrations
        else "Not applicable: no breaking fragment in this release."
    )
    return f"""## Linked issue

{refs}

## Impact

- Change and reason: prepare release {version} (bump: {impact}) from the
  pending `changelog.d` fragments.
- Affected paths and exact periods: `CHANGELOG.md`, `pyproject.toml`,
  `CITATION.cff`, `uv.lock`, `changelog.d/`; all periods.
- Compatibility and limitations: public API additions {len(additions)},
  removals {len(removals)} compared with the last released tag
  `{baseline.get("tag", "unknown")}`; see the limitations below.
{bullets}

## Changelog

Compiled {len(fragments)} fragments into `CHANGELOG.md`.

## Migration:

{migration_block}

## Tier 2 quotations

Not applicable: release preparation only.

## Tests

- Commands run and results: release preparation checked version agreement and
  classified fragments against the baseline; full CI runs on this PR head.
- CI status and untested items: pending CI on this pull request head.
- Baseline: loaded the model and routes at tag `{baseline["tag"]}` with current dependencies.
  Review changes to semantics, types and periods separately.
- Compatibility limitations:
{limitation_text}
- Trusted Publishing: `cd.yaml` publishes after this release pull request is
  reviewed, approved and merged; a human merges it (no auto-merge), and the
  `pypi` environment protection decides whether an upload also waits for
  approval.
"""


def check_migration_in_body(body: str) -> bool:
    """Return whether the PR body has a non-empty Migration heading or line."""
    return bool(extract_migration(body))


def check_versions_agree(root: Path, version: str) -> list[str]:
    errors = []
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"$', pyproject, re.MULTILINE)
    if not match or match.group(1) != version:
        errors.append("pyproject.toml version does not match " + version)
    citation = root / "CITATION.cff"
    if citation.is_file():
        text = citation.read_text(encoding="utf-8")
        if not re.search(rf"^version: {re.escape(version)}$", text, re.MULTILINE):
            errors.append("CITATION.cff version does not match " + version)
    else:
        errors.append("CITATION.cff is missing.")
    lock = root / "uv.lock"
    if lock.is_file():
        text = lock.read_text(encoding="utf-8")
        block = re.search(
            r'^name = "openfisca-morocco"\nversion = "([^"]+)"',
            text,
            re.MULTILINE,
        )
        if not block or block.group(1) != version:
            errors.append("uv.lock project version does not match " + version)
    else:
        errors.append("uv.lock is missing.")
    changelog = root / "CHANGELOG.md"
    if changelog.is_file():
        heading = re.search(
            r"^##\s+([^\s]+)\s+-", changelog.read_text(encoding="utf-8"), re.MULTILINE
        )
        if not heading or heading.group(1) != version:
            errors.append("CHANGELOG.md top heading does not match " + version)
    else:
        errors.append("CHANGELOG.md is missing.")
    return errors
