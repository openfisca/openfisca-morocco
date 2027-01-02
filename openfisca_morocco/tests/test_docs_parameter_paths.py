"""Regression tests for parameter identifiers referenced in documentation.

Issue #293: after the OUT-03 parameter-tree reorganisation, documentation must
use the fully-qualified parameter ids exposed by the tax-benefit system,
including the top-level folder (for example ``retraite.rcar.pension_minimale``
instead of the shorthand ``rcar.pension_minimale``). Shorthand is not directly
usable in the parameter explorer or the ``/parameter/<id>`` API.

The text-level checker is pure so its positive and negative controls run
without a filesystem; :func:`find_docs_parameter_errors` walks the docs tree.
"""

import re
from pathlib import Path
from typing import NamedTuple

import pytest

from openfisca_morocco import CountryTaxBenefitSystem

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_ROOT = REPO_ROOT / "docs"

# Current first segments of the parameter tree. A dotted token starting with
# one of these is intended as a parameter id, so an unknown one is a stale
# path (renamed leaf or typo), not ordinary dotted prose.
PARAMETER_ROOTS = frozenset(
    {
        "fiscalite_indirecte",
        "fiscalite_locale",
        "impot_revenu",
        "impot_societes",
        "marche_travail",
        "prelevements_sociaux",
        "prestations",
        "produits_subventionnes",
        "retraite",
    }
)

# Dotted tokens whose final segment is a file extension are file names rather
# than parameter ids (for example ``marche_travail.py`` or ``retraite.md``).
FILE_EXTENSIONS = frozenset(
    {
        "py",
        "yaml",
        "yml",
        "md",
        "json",
        "csv",
        "txt",
        "sh",
        "html",
        "css",
        "js",
    }
)

# Inline code spans that are themselves a single dotted token.
BACKTICK_TOKEN_RE = re.compile(r"`([^`\s]+)`")
# Concrete /parameter/<id> links; {id} and {name} templates do not match.
PARAMETER_URL_RE = re.compile(r"/parameter/([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+)")


class ParameterPathFinding(NamedTuple):
    source: str
    line: int
    token: str
    kind: str  # "shorthand" or "stale"
    replacement: "str | None"


def build_valid_parameter_ids() -> "set[str]":
    """Return every parameter node name, matching the issue #293 audit."""
    system = CountryTaxBenefitSystem()
    return {parameter.name for parameter in system.parameters.get_descendants()}


def classify_parameter_token(token, valid_ids):
    """Classify one dotted candidate against the live parameter tree.

    Returns ``(kind, replacement)`` for a documentation error, or ``None``
    when the token is valid or must be ignored (file names, Python module
    paths and other dotted prose).
    """
    if token in valid_ids:
        return None

    if token.rsplit(".", 1)[-1].lower() in FILE_EXTENSIONS:
        return None

    # The leading dot enforces a segment boundary, so `taxe_habitation.bareme`
    # cannot suffix-match `taxe_habitation.bareme_taxe_urbaine`.
    suffix_matches = [
        parameter_id for parameter_id in valid_ids if parameter_id.endswith("." + token)
    ]
    if len(suffix_matches) == 1:
        return "shorthand", suffix_matches[0]

    if token.split(".", 1)[0] in PARAMETER_ROOTS:
        return "stale", None

    return None


def find_parameter_errors_in_text(text, valid_ids, source="<markdown>"):
    """Pure checker for one Markdown document's text."""
    findings = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        candidates = [
            match.group(1)
            for match in BACKTICK_TOKEN_RE.finditer(line)
            if "." in match.group(1)
        ]
        candidates.extend(match.group(1) for match in PARAMETER_URL_RE.finditer(line))
        for token in candidates:
            verdict = classify_parameter_token(token, valid_ids)
            if verdict is None:
                continue
            kind, replacement = verdict
            findings.append(
                ParameterPathFinding(
                    source=source,
                    line=line_number,
                    token=token,
                    kind=kind,
                    replacement=replacement,
                )
            )
    return findings


def find_docs_parameter_errors(docs_root, valid_ids):
    """Scan every ``docs/**/*.md`` file and aggregate path findings."""
    findings = []
    for path in sorted(Path(docs_root).rglob("*.md")):
        findings.extend(
            find_parameter_errors_in_text(
                path.read_text(encoding="utf-8"),
                valid_ids,
                source=str(path),
            )
        )
    return findings


def format_findings(findings):
    lines = []
    for finding in findings:
        if finding.kind == "shorthand":
            lines.append(
                f"{finding.source}:{finding.line}: `{finding.token}` is "
                f"shorthand; use `{finding.replacement}`"
            )
        else:
            lines.append(
                f"{finding.source}:{finding.line}: `{finding.token}` is not a "
                "valid parameter id (stale path, renamed leaf or typo)"
            )
    return "\n".join(lines)


@pytest.fixture(scope="module")
def valid_ids():
    return build_valid_parameter_ids()


def test_docs_tree_uses_valid_parameter_paths(valid_ids):
    findings = find_docs_parameter_errors(DOCS_ROOT, valid_ids)
    assert not findings, "Documentation parameter path errors:\n" + format_findings(
        findings
    )


def test_shorthand_in_memory_is_flagged_with_full_replacement(valid_ids):
    markdown = "Use `rcar.pension_minimale` here.\n"
    findings = find_parameter_errors_in_text(markdown, valid_ids, "control.md")
    assert len(findings) == 1
    finding = findings[0]
    assert finding.kind == "shorthand"
    assert finding.token == "rcar.pension_minimale"
    assert finding.replacement == "retraite.rcar.pension_minimale"


def test_fully_qualified_id_in_memory_passes(valid_ids):
    markdown = "Use `retraite.rcar.pension_minimale` here.\n"
    assert find_parameter_errors_in_text(markdown, valid_ids) == []


def test_stale_root_path_is_flagged(valid_ids):
    findings = find_parameter_errors_in_text(
        "See `fiscalite_indirecte.tva.article100`.\n", valid_ids
    )
    assert len(findings) == 1
    assert findings[0].kind == "stale"
    assert findings[0].replacement is None


def test_file_name_tokens_are_ignored(valid_ids):
    markdown = "`marche_travail.py` and [`retraite.md`](retraite.md).\n"
    assert find_parameter_errors_in_text(markdown, valid_ids) == []


def test_python_module_paths_are_ignored(valid_ids):
    markdown = "Import `openfisca_morocco.tva.article100` first.\n"
    assert find_parameter_errors_in_text(markdown, valid_ids) == []


def test_parameter_url_shorthand_is_flagged(valid_ids):
    markdown = "[pension](/parameter/rcar.pension_minimale)\n"
    findings = find_parameter_errors_in_text(markdown, valid_ids)
    assert len(findings) == 1
    assert findings[0].kind == "shorthand"
    assert findings[0].replacement == "retraite.rcar.pension_minimale"
