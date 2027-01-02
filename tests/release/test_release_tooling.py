"""Offline tests for release preparation, PR checks, CD states and verification."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import cd_state
import check_pr_fragments
import cut_release
import release_lib
import release_pr
import verify_release

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}


@pytest.fixture(autouse=True)
def isolate_event(monkeypatch):
    for key in (
        "GITHUB_EVENT_PATH",
        "GITHUB_OUTPUT",
        "GITHUB_STEP_SUMMARY",
        "GH_TOKEN",
        "GITHUB_TOKEN",
    ):
        monkeypatch.delenv(key, raising=False)


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        env=GIT_ENV,
    )
    return result.stdout.strip()


def write_tree(
    root: Path,
    version: str = "0.28.0",
    snapshot_version: str | None = None,
    names: list[str] | None = None,
) -> None:
    names = names or ["impot_sur_le_revenu"]
    snapshot_version = snapshot_version or version
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "openfisca-morocco"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    (root / "CITATION.cff").write_text(
        f'cff-version: 1.2.0\nversion: {version}\ndate-released: "2026-12-31"\n',
        encoding="utf-8",
    )
    (root / "CHANGELOG.md").write_text(
        f"## {version} - 2026-12-31\n\n- Previous entry.\n", encoding="utf-8"
    )
    (root / "uv.lock").write_text(
        f'version = 1\n\n[[package]]\nname = "openfisca-morocco"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    snapshot = root / "openfisca_morocco" / "tests"
    snapshot.mkdir(parents=True, exist_ok=True)
    (snapshot.parent / "__init__.py").write_text("")
    (snapshot.parent / "api.py").write_text(f"""from types import SimpleNamespace as NS
def create_app(system):
    return NS(url_map=NS(iter_rules=lambda: [NS(rule='/spec')]))
def CountryTaxBenefitSystem():
    return NS(variables={names!r}, parameters=NS(get_descendants=lambda: [NS(name='param')]))
""")
    (snapshot / "api_surface.json").write_text(
        json.dumps(
            {
                "version": snapshot_version,
                "variables": sorted(names),
                "parameters": ["param"],
                "endpoints": ["/spec"],
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    fragments = root / "changelog.d"
    fragments.mkdir(exist_ok=True)
    (fragments / "README.md").write_text("# Fragments\n", encoding="utf-8")


def install_fake_uv(root: Path, bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    script = bin_dir / "uv"
    script.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import pathlib, re
py = pathlib.Path("pyproject.toml").read_text(encoding="utf-8")
version = re.search(r'^version = "([^"]+)"', py, re.M).group(1)
lock = pathlib.Path("uv.lock")
text = lock.read_text(encoding="utf-8")
text = re.sub(
    r'(name = "openfisca-morocco"\\nversion = ")[^"]+(")',
    lambda m: m.group(1) + version + m.group(2),
    text,
)
lock.write_text(text, encoding="utf-8")
PY
""",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR)


def test_fragment_parsing_and_validation():
    fragment = release_lib.parse_fragment(
        "<!-- bump: patch -->\n\n- **Fix**: something (#284).\n", "284.md"
    )
    assert fragment.issue == 284
    assert fragment.bump == "patch"
    assert fragment.body == "- **Fix**: something (#284)."
    with pytest.raises(release_lib.ReleaseError, match="first line"):
        release_lib.parse_fragment("- **Legacy**: no marker (#12).\n", "12.md")
    with pytest.raises(release_lib.ReleaseError, match="numbered by its linked issue"):
        release_lib.parse_fragment("<!-- bump: patch -->\n- x\n", "notes.md")
    with pytest.raises(release_lib.ReleaseError, match="Migration"):
        release_lib.parse_fragment("<!-- bump: breaking -->\n- break (#1).\n", "1.md")
    breaking = release_lib.parse_fragment(
        "<!-- bump: breaking -->\n- break (#1).\n## Migration:\nrename calls\n",
        "1.md",
    )
    assert breaking.migration == "rename calls"
    assert "Migration" in release_lib.render_bullet(breaking)


def test_bump_classification_and_pre_one_rules():
    assert release_lib.next_version("0.28.0", "patch") == "0.28.1"
    assert release_lib.next_version("0.28.0", "minor") == "0.29.0"
    assert release_lib.next_version("0.28.0", "breaking") == "0.29.0"
    with pytest.raises(release_lib.ReleaseError, match="0.x"):
        release_lib.next_version("1.2.3", "breaking")
    assert release_lib.next_version("0.99.0", "minor") == "0.100.0"
    fragments = [
        release_lib.parse_fragment("<!-- bump: patch -->\n- fix (#1).\n", "1.md"),
        release_lib.parse_fragment("<!-- bump: minor -->\n- add (#2).\n", "2.md"),
    ]
    assert release_lib.max_impact(fragments) == "minor"
    no_changes = {"additions": [], "removals": []}
    assert release_lib.effective_impact(fragments, no_changes) == "minor"


def test_baseline_additions_removals_and_stale_snapshot(tmp_path):
    root = tmp_path
    write_tree(root, version="0.27.0", snapshot_version="0.27.0", names=["a"])
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "baseline")
    git(root, "tag", "0.27.0")
    write_tree(root, version="0.27.0", snapshot_version="0.27.0", names=["a", "b"])
    (root / "openfisca_morocco/tests/api_surface.json").unlink()
    git(root, "add", ".")
    git(root, "commit", "-qm", "add b")
    baseline = release_lib.inspect_baseline(root, "0.27.0")
    assert baseline["tag"] == "0.27.0"
    assert baseline["changes"]["additions"] == ["b"]
    assert "response fields" in baseline["limitations"][0]
    patch = release_lib.parse_fragment("<!-- bump: patch -->\n- fix (#1).\n", "1.md")
    assert release_lib.effective_impact([patch], baseline["changes"]) == "minor"

    git(root, "tag", "0.28.0")
    write_tree(root, version="0.29.0", snapshot_version="0.29.0", names=["a"])
    baseline = release_lib.inspect_baseline(root, "0.28.0")
    assert baseline["changes"]["removals"] == ["b"]
    with pytest.raises(release_lib.ReleaseError, match="Public names were removed"):
        release_lib.effective_impact([patch], baseline["changes"])
    breaking = release_lib.parse_fragment(
        "<!-- bump: breaking -->\n- break (#2).\n## Migration:\ndrop b\n", "2.md"
    )
    assert release_lib.effective_impact([breaking], baseline["changes"]) == "breaking"

    write_tree(root, version="0.28.0", snapshot_version="0.26.0", names=["a"])
    baseline = release_lib.inspect_baseline(root, "0.28.0")
    assert baseline["changes"]["removals"] == ["b"]


def test_baseline_missing_tag_fails_explicitly(tmp_path):
    write_tree(tmp_path)
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "initial")
    with pytest.raises(release_lib.ReleaseError, match="No released"):
        release_lib.inspect_baseline(tmp_path, "0.28.0")


def test_cut_release_compiles_metadata_and_preserves_unrelated(tmp_path):
    write_tree(tmp_path)
    (tmp_path / "changelog.d" / "284.md").write_text(
        "<!-- bump: minor -->\n- **Change**: new thing (#284).\n## Migration:\nupdate paths\n",
        encoding="utf-8",
    )
    (tmp_path / "unrelated.txt").write_text("keep me\n", encoding="utf-8")
    count = cut_release.cut_release(
        "0.29.0", root=tmp_path, today="2026-12-31", run_lock=False
    )
    assert count == 1
    changelog = (tmp_path / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog.startswith("## 0.29.0 - 2026-12-31\n")
    assert "<!-- bump" not in changelog
    assert "**Change**: new thing (#284)." in changelog
    assert "## Migration:\nupdate paths" in changelog
    assert not (tmp_path / "changelog.d" / "284.md").exists()
    assert (tmp_path / "unrelated.txt").read_text(encoding="utf-8") == "keep me\n"
    assert 'version = "0.29.0"' in (tmp_path / "pyproject.toml").read_text(
        encoding="utf-8"
    )
    assert "version: 0.29.0" in (tmp_path / "CITATION.cff").read_text(encoding="utf-8")


def test_release_prepare_and_retry_with_refresh(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    write_tree(root, version="0.27.0", snapshot_version="0.27.0")
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "baseline")
    git(root, "tag", "0.27.0")
    write_tree(root, version="0.28.0", snapshot_version="0.28.0")
    (root / "changelog.d" / "284.md").write_text(
        "<!-- bump: patch -->\n\n- **Fix**: release tooling (#284).\n", encoding="utf-8"
    )
    (root / "unrelated.txt").write_text("preserve\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "pending fragment")
    git(root, "tag", "0.28.0")
    install_fake_uv(root, tmp_path / "bin")
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}:{os.environ['PATH']}")

    meta = release_pr.prepare(root, today="2026-12-31")
    assert meta["noop"] is False
    assert meta["version"] == "0.28.1"
    assert meta["bump"] == "patch"
    assert meta["branch"] == "release/next"
    assert meta["title"] == "[tier 3] chore(release): prepare 0.28.1"
    assert meta["issues"] == [284]
    assert "Refs #284" in meta["body"]
    assert "## Linked issue" in meta["body"]
    assert "## Migration:" in meta["body"]
    assert "## Tier 2 quotations" in meta["body"]
    assert "## Tests" in meta["body"]
    assert (root / "unrelated.txt").read_text(encoding="utf-8") == "preserve\n"
    assert release_lib.check_versions_agree(root, "0.28.1") == []

    retry = release_pr.prepare(root, today="2026-12-31")
    assert retry["noop"] is True

    git(root, "restore", ".")
    (root / "changelog.d" / "290.md").write_text(
        "<!-- bump: minor -->\n\n- **Feature**: next thing (#290).\n", encoding="utf-8"
    )
    refreshed = release_pr.prepare(root, today="2026-12-31")
    assert refreshed["noop"] is False
    assert refreshed["version"] == "0.29.0"
    assert refreshed["issues"] == [284, 290]


def test_body_refs_excludes_template_and_hidden_examples():
    assert (
        check_pr_fragments.body_refs(
            "`Refs #1` <!-- Closes #2 -->\n```\nRefs #3\n```\nRefs #4bad"
        )
        == set()
    )
    assert check_pr_fragments.body_refs(
        "Closes #7\nRefs https://github.com/openfisca/openfisca-morocco/issues/9"
    ) == {7}
    assert not release_lib.extract_migration("Migration: without a heading")


def test_pr_body_requires_refs_and_migration():
    fragment = release_lib.parse_fragment(
        "<!-- bump: patch -->\n- fix (#284).\n", "284.md"
    )
    with pytest.raises(release_lib.ReleaseError, match="Refs #N"):
        check_pr_fragments.check_body([fragment], "No link")
    check_pr_fragments.check_body([fragment], "Refs #284 and Refs #290")
    breaking = release_lib.parse_fragment(
        "<!-- bump: breaking -->\n- break (#7).\n## Migration:\nadapt\n",
        "7.md",
    )
    with pytest.raises(release_lib.ReleaseError, match="Migration"):
        check_pr_fragments.check_body(
            [breaking], "Refs #7\n## Migration\n<!-- template comment -->"
        )
    check_pr_fragments.check_body(
        [breaking], "Refs #7\n## Migration:\n\nUpdate reform calls.\n"
    )


def test_pr_shell_check_merge_base_negative_control(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    write_tree(root, version="0.28.0", snapshot_version="0.28.0")
    (root / "changelog.d" / "100.md").write_text(
        "<!-- bump: patch -->\n- old (#100).\n", encoding="utf-8"
    )
    model = root / "openfisca_morocco" / "model.py"
    model.write_text("VALUE = 1\n", encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "base")
    base_sha = git(root, "rev-parse", "HEAD")
    model.write_text("VALUE = 2\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "functional change without new fragment")

    env = {
        **os.environ,
        "GITHUB_REF": "refs/heads/feature",
        "RELEASE_BASE_SHA": base_sha,
        "PR_BODY": "Refs #284",
    }
    env.pop("GH_TOKEN", None)
    result = subprocess.run(
        ["bash", str(ROOT / ".github" / "is-version-number-acceptable.sh")],
        cwd=root,
        env=env,
        check=False,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 2, result.stdout + result.stderr
    assert "No changelog fragment" in result.stderr

    (root / "changelog.d/100.md").write_text(
        "<!-- bump: patch -->\n- Edited old work (#100).\n"
    )
    git(root, "commit", "-qam", "edit unrelated old fragment")
    env["PR_BODY"] = "Refs #100"
    result = subprocess.run(
        [ROOT / ".github/is-version-number-acceptable.sh"],
        cwd=root,
        env=env,
        check=False,
    )
    assert result.returncode == 2
    git(root, "restore", "--source", base_sha, "changelog.d/100.md")

    (root / "changelog.d" / "284.md").write_text(
        "<!-- bump: patch -->\n- new (#284).\n", encoding="utf-8"
    )
    git(root, "add", ".")
    git(root, "commit", "-qm", "add fragment")
    env["PR_BODY"] = "Fixes things\n\nRefs #284"
    result = subprocess.run(
        ["bash", str(ROOT / ".github" / "is-version-number-acceptable.sh")],
        cwd=root,
        env=env,
        check=False,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    (root / "changelog.d" / "284.md").write_text(
        "- legacy no marker (#284).\n", encoding="utf-8"
    )
    git(root, "add", ".")
    git(root, "commit", "-qm", "break fragment format")
    result = subprocess.run(
        ["bash", str(ROOT / ".github" / "is-version-number-acceptable.sh")],
        cwd=root,
        env=env,
        check=False,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 2
    assert "first line" in result.stderr


def test_pr_shell_release_pr_path_requires_changelog(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    write_tree(root, version="0.28.0", snapshot_version="0.28.0")
    model = root / "openfisca_morocco" / "model.py"
    model.write_text("VALUE = 1\n", encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "base")
    base_sha = git(root, "rev-parse", "HEAD")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "openfisca-morocco"\nversion = "0.29.0"\n', encoding="utf-8"
    )
    git(root, "add", ".")
    git(root, "commit", "-qm", "bump without changelog")
    env = {
        **os.environ,
        "GITHUB_REF": "refs/heads/release/next",
        "RELEASE_BASE_SHA": base_sha,
        "PR_BODY": "Refs #284",
    }
    env.pop("GH_TOKEN", None)
    result = subprocess.run(
        ["bash", str(ROOT / ".github" / "is-version-number-acceptable.sh")],
        cwd=root,
        env=env,
        check=False,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 2
    assert "CHANGELOG.md" in result.stderr
    (root / "CHANGELOG.md").write_text(
        "## 0.29.0 - 2026-12-31\n\n- Release.\n", encoding="utf-8"
    )
    git(root, "add", ".")
    git(root, "commit", "-qm", "add changelog")
    result = subprocess.run(
        ["bash", str(ROOT / ".github" / "is-version-number-acceptable.sh")],
        cwd=root,
        env=env,
        check=False,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 2, "A version and heading alone are not a release"


def test_cd_state_classification():
    files = [
        {"filename": "openfisca_morocco-0.28.0-py3-none-any.whl"},
        {"filename": "openfisca_morocco-0.28.0.tar.gz"},
    ]
    assert cd_state.classify_state("0.28.0", "abc", files)[0] == "skip"
    assert cd_state.classify_state("0.28.0", None, files)[0] == "reconcile-tag"
    assert cd_state.classify_state("0.28.0", "abc", [])[0] == "fail"
    assert cd_state.classify_state("0.28.0", None, [])[0] == "publish"
    assert cd_state.classify_state("0.28.0", "abc", files[:1])[0] == "fail"
    assert cd_state.classify_state("0.28.0", None, files[:1])[0] == "fail"
    assert cd_state.files_complete(files) is True
    assert cd_state.files_complete(files[:1]) is False
    assert cd_state.classify_state("0.28.1", None, files)[0] == "fail"
    assert (
        cd_state.classify_state(
            "0.28.0", None, [{**item, "yanked": True} for item in files]
        )[0]
        == "fail"
    )


def test_cd_state_release_commit_and_tag(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    write_tree(root, version="0.27.0")
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "old")
    write_tree(root, version="0.28.0")
    git(root, "add", ".")
    git(root, "commit", "-qm", "release version")
    release_sha = git(root, "rev-parse", "HEAD")
    assert cd_state.release_commit(root, "0.28.0") == release_sha
    assert cd_state.git_tag_commit(root, "0.28.0") is None
    git(root, "tag", "0.28.0", release_sha)
    assert cd_state.git_tag_commit(root, "0.28.0") == release_sha


def test_verify_release_dist_and_origin_helpers(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    wheel = dist / "openfisca_morocco-0.28.0-py3-none-any.whl"
    sdist = dist / "openfisca_morocco-0.28.0.tar.gz"
    wheel.write_bytes(b"wheel")
    sdist.write_bytes(b"sdist")
    hashes = verify_release.dist_hashes(dist)
    assert set(hashes) == {wheel.name, sdist.name}
    files = [
        {"filename": name, "digests": {"sha256": digest}}
        for name, digest in hashes.items()
    ]
    verify_release.validate_dist_files(files, hashes)
    with pytest.raises(verify_release.VerificationError, match="do not match"):
        verify_release.validate_dist_files(
            files, {wheel.name: "0" * 64, sdist.name: hashes[sdist.name]}
        )
    with pytest.raises(verify_release.VerificationError, match="wheel and an sdist"):
        verify_release.validate_dist_files(files[:1])
    checkout = tmp_path / "checkout"
    good = str(
        tmp_path
        / "venv"
        / "lib"
        / "site-packages"
        / "openfisca_morocco"
        / "__init__.py"
    )
    verify_release.check_import_origin(good, checkout)
    with pytest.raises(verify_release.VerificationError, match="checkout"):
        verify_release.check_import_origin(
            str(checkout / "site-packages" / "openfisca_morocco.py"), checkout
        )
    with pytest.raises(verify_release.VerificationError, match="site-packages"):
        verify_release.check_import_origin(
            str(checkout / "openfisca_morocco" / "__init__.py"), checkout
        )
    with pytest.raises(verify_release.VerificationError, match="site-packages"):
        verify_release.check_import_origin(
            str(tmp_path / "elsewhere" / "openfisca_morocco.py"), checkout
        )


def test_verify_release_tag_check(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    write_tree(root, version="0.28.0")
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "release")
    commit = git(root, "rev-parse", "HEAD")
    with pytest.raises(verify_release.VerificationError, match="missing"):
        verify_release.check_tag(root, "0.28.0", commit)
    git(root, "tag", "0.28.0", commit)
    verify_release.check_tag(root, "0.28.0", commit)
    with pytest.raises(verify_release.VerificationError, match="points to"):
        verify_release.check_tag(root, "0.28.0", "0" * 40)


def test_release_cli_and_cd_require_matching_merged_pr(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    write_tree(root)
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "published")
    git(root, "tag", "0.28.0")
    (root / "changelog.d/284.md").write_text("<!-- bump: patch -->\n- Fix (#284).\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "pending")
    base = git(root, "rev-parse", "HEAD")
    bin_dir = tmp_path / "bin"
    install_fake_uv(root, bin_dir)
    gh = bin_dir / "gh"
    gh.write_text('#!/bin/sh\ncat "$FAKE_RESPONSE"\n')
    gh.chmod(0o755)
    response = tmp_path / "pr.json"
    registry = tmp_path / "registry.json"
    registry.write_text('{"releases":{"0.28.0":[{}]}}')
    repo = "openfisca/openfisca-morocco"
    env = {
        **os.environ,
        "GITHUB_REPOSITORY": repo,
        "FAKE_RESPONSE": str(response),
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "PR_BODY": "Refs #284",
        "GITHUB_REF": "refs/pull/1/merge",
        "GITHUB_BASE_SHA": base,
        "PYTHON_BIN": sys.executable,
    }

    def run(*args):
        return subprocess.run(
            args, cwd=root, env=env, text=True, capture_output=True, check=False
        )

    prep = run(sys.executable, SCRIPTS / "release_pr.py", "--root", root)
    assert prep.returncode == 0, prep.stderr
    git(root, "add", ".")
    git(root, "commit", "-qm", "release")
    sha = git(root, "rev-parse", "HEAD")
    gate = ROOT / ".github/is-version-number-acceptable.sh"
    result = run(gate)
    assert result.returncode == 0, result.stderr
    env["PR_BODY"] = "Refs #285"
    assert run(gate).returncode != 0
    state = (
        sys.executable,
        SCRIPTS / "cd_state.py",
        "--root",
        root,
        "--pypi-url",
        registry.as_uri(),
    )
    response.write_text("[]")
    assert run(*state).returncode != 0
    pr = {
        "merged_at": "2026-12-31",
        "merge_commit_sha": sha,
        "base": {"ref": "main"},
        "head": {"ref": "release/next", "repo": {"full_name": repo}},
        "title": "[tier 3] chore(release): prepare 0.28.1",
        "body": "Refs #284",
    }
    response.write_text(json.dumps([pr]))
    result = run(*state)
    assert result.returncode == 0 and "ready to publish" in result.stdout, result.stderr
    response.write_text(json.dumps([{**pr, "merge_commit_sha": base}]))
    assert run(*state).returncode != 0
    response.write_text(json.dumps([pr]))
    (root / "changelog.d/285.md").write_text("<!-- bump: minor -->\n- Next (#285).\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "new work")
    assert run(*state).returncode != 0
    assert run(gate).returncode != 0
    files = [
        {"filename": "openfisca_morocco-0.28.1-py3-none-any.whl"},
        {"filename": "openfisca_morocco-0.28.1.tar.gz"},
    ]
    registry.write_text(json.dumps({"releases": {"0.28.1": files}}))
    result = run(*state)
    assert result.returncode == 0 and "without re-uploading" in result.stdout, (
        result.stderr
    )
    git(root, "tag", "0.28.1", base)
    assert run(*state).returncode != 0


def test_docs_event_requires_verified_issue(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "README.md").write_text("one")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "base")
    (tmp_path / "README.md").write_text("two")
    git(tmp_path, "commit", "-qam", "docs")
    event = tmp_path / "event.json"
    gh = tmp_path / "gh"
    gh.write_text("""#!/bin/sh
case "$2" in
  repos/example/repo/issues/284) echo '{"number":284}' ;;
  repos/example/repo/issues/7) echo '{"number":7,"pull_request":{}}' ;;
  *) exit 1 ;;
esac
""")
    gh.chmod(0o755)
    env = {
        **os.environ,
        "GITHUB_REPOSITORY": "example/repo",
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "GH_TOKEN": "fixture",
        "GITHUB_EVENT_PATH": str(event),
        "GITHUB_BASE_SHA": "HEAD^",
        "GITHUB_REF": "refs/pull/1/merge",
    }
    for body, expected in [
        ("Refs #N", 2),
        ("Refs #7", 2),
        ("Refs #99", 2),
        ("Closes #284\n$(touch injected)", 0),
    ]:
        event.write_text(json.dumps({"pull_request": {"body": body}}))
        result = subprocess.run(
            [ROOT / ".github/is-version-number-acceptable.sh"],
            cwd=tmp_path,
            env=env,
            check=False,
        )
        assert result.returncode == expected
        assert not (tmp_path / "injected").exists()
