#!/usr/bin/env python3
"""Verify a live release: PyPI files, tag, fresh install, packaged tests and a calculation."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

PYPI_URL = "https://pypi.org/pypi/openfisca-morocco/json"

CALCULATION = """
from openfisca_core.simulations import SimulationBuilder
from openfisca_morocco import CountryTaxBenefitSystem

tbs = CountryTaxBenefitSystem()
simulation = SimulationBuilder().build_from_dict(
    tbs,
    {
        "persons": {
            "Salarie": {
                "salaire_brut_global": {"2025": 120_000},
                "salaire_brut": {"2025": 120_000},
            }
        },
        "households": {"Menage": {"adults": ["Salarie"]}},
    },
)
value = float(simulation.calculate("impot_sur_le_revenu", "2025")[0])
assert abs(value - 7218.72) < 0.05, value
print(value)
"""


class VerificationError(RuntimeError):
    pass


def fetch_pypi_files(version: str, url: str = PYPI_URL) -> list[dict]:
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            data = json.load(response)
    except (
        urllib.error.URLError,
        TimeoutError,
        json.JSONDecodeError,
        OSError,
    ) as error:
        raise VerificationError(f"Cannot read PyPI JSON: {error}") from error
    files = data.get("releases", {}).get(version)
    if not isinstance(files, list) or not files:
        raise VerificationError(f"PyPI has no files for {version}.")
    return files


def dist_hashes(dist_dir: Path) -> dict[str, str]:
    hashes = {}
    for path in sorted(dist_dir.iterdir()):
        if path.is_file() and (path.suffix == ".whl" or path.name.endswith(".tar.gz")):
            hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def validate_dist_files(
    files: list[dict], expected: dict[str, str] | None = None
) -> None:
    names = [item.get("filename", "") for item in files if isinstance(item, dict)]
    if not any(name.endswith(".whl") for name in names) or not any(
        name.endswith(".tar.gz") for name in names
    ):
        raise VerificationError(
            f"PyPI files must include a wheel and an sdist; got {sorted(names)}."
        )
    if expected is not None:
        actual = {
            item.get("filename", ""): item.get("digests", {}).get("sha256", "")
            for item in files
            if isinstance(item, dict)
        }
        if actual != expected:
            raise VerificationError(
                "PyPI files do not match the built distributions: "
                f"expected {sorted(expected)}, got {sorted(actual)}."
            )


def check_import_origin(reported_path: str, checkout: Path) -> None:
    resolved = Path(reported_path).resolve()
    checkout = checkout.resolve()
    if "site-packages" not in resolved.parts:
        raise VerificationError(
            f"Imported package is not from site-packages: {resolved}"
        )
    if resolved == checkout or checkout in resolved.parents:
        raise VerificationError(f"Imported package came from the checkout: {resolved}")


def check_tag(root: Path, version: str, expected_commit: str) -> None:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{version}^{{commit}}"],
        cwd=root,
        check=False,
        text=True,
        capture_output=True,
    )
    actual = result.stdout.strip()
    if result.returncode != 0 or not actual:
        raise VerificationError(f"Tag {version} is missing.")
    if not expected_commit or actual != expected_commit:
        raise VerificationError(
            f"Tag {version} points to {actual}, expected {expected_commit}."
        )


def _run(command: list[str], cwd: Path, input_text: str | None = None) -> str:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        command,
        cwd=cwd,
        check=False,
        input=input_text,
        text=True,
        capture_output=True,
        env=env,
    )
    if result.returncode != 0:
        raise VerificationError(
            f"Command failed ({' '.join(command)}): "
            f"{result.stderr.strip() or result.stdout.strip()}"
        )
    return result.stdout.strip()


def verify_installed_package(version: str, checkout: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="openfisca-verify-") as tmp:
        temp = Path(tmp)
        venv = temp / "venv"
        _run([sys.executable, "-m", "venv", str(venv)], temp)
        python = str(venv / "bin" / "python")
        _run(
            [
                python,
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-cache-dir",
                f"openfisca-morocco=={version}",
            ],
            temp,
        )
        installed = _run(
            [
                python,
                "-c",
                "from importlib.metadata import version; print(version('openfisca-morocco'))",
            ],
            temp,
        )
        if installed != version:
            raise VerificationError(f"Installed {installed}, expected {version}")
        origin = _run(
            [
                python,
                "-c",
                (
                    "import openfisca_morocco, pathlib; "
                    "print(pathlib.Path(openfisca_morocco.__file__).resolve())"
                ),
            ],
            temp,
        )
        check_import_origin(origin, checkout)
        if not Path(origin).is_relative_to(venv):
            raise VerificationError(f"Import outside fresh environment: {origin}")
        tests_dir = str(Path(origin).parent / "tests")
        if not any(Path(tests_dir).rglob("*.yaml")):
            raise VerificationError(f"Packaged tests directory is missing: {tests_dir}")
        _run(
            [
                str(venv / "bin" / "openfisca"),
                "test",
                "--country-package",
                "openfisca_morocco",
                tests_dir,
            ],
            temp,
        )
        value = _run([python, "-c", CALCULATION], temp)
        print(f"Representative calculation (impot_sur_le_revenu 2025): {value}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--dist-dir", type=Path)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parent.parent
    )
    parser.add_argument("--pypi-url", default=PYPI_URL)
    args = parser.parse_args()
    try:
        files = fetch_pypi_files(args.version, args.pypi_url)
        expected = dist_hashes(args.dist_dir) if args.dist_dir else None
        validate_dist_files(files, expected)
        check_tag(args.root, args.version, args.expected_commit)
        verify_installed_package(args.version, args.root)
    except VerificationError as error:
        print(f"Release verification failed: {error}", file=sys.stderr)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(
                os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8"
            ) as handle:
                handle.write(
                    f"## Release {args.version}: failed verification\n\n{error}\n"
                )
        return 1
    summary = f"Release {args.version} verified: files, tag, fresh install, packaged tests and calculation."
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(f"## {summary}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
