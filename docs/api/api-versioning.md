# API versioning and deprecation

The public contract of the package is everything a downstream user can name:

| Surface | Examples |
|---|---|
| Variable names | `impot_sur_le_revenu`, `tva_nette_a_payer` |
| Parameter paths | `impot_revenu.bareme`, `fiscalite_indirecte.tva.taux.normal.taux` |
| HTTP endpoints | `/calculate`, `/parameters`, `/parameter/{parameterID}` |
| Response fields | `documentation`, `metadata.reference`, `values`, `brackets` |

## Version number

The package follows [SemVer](https://semver.org) for this contract only, as
described in [CONTRIBUTING](https://github.com/openfisca/openfisca-morocco/blob/main/CONTRIBUTING.md):

- **Patch (`0.18.x`)**: a calculation fix, a documentation or packaging change.
- **Minor (`0.x`.0)**: a new variable or domain, **or any breaking change**
  while the package is below 1.0 (renaming or removing a variable, a parameter
  path or a response field).
- **Major (`1.0.0` and after)**: a breaking change once the package is 1.0.

The Web API reports this same version: `GET /spec` returns it in
`info.version`, alongside the country package name in the response headers
(`Country-Package`, `Country-Package-Version`).

## What counts as breaking

Breaking:

- removing or renaming a variable, a parameter path or an endpoint;
- removing a response field, or changing its type or unit;
- changing the meaning of a value (a different base, a different unit) without
  a rename.

Not breaking:

- adding a variable, a parameter or an endpoint;
- adding an optional response field;
- correcting a calculation (use a `patch` fragment), even if
  some numbers change.

## Deprecation window

When a name must go:

1. Open an issue that names the old and new names and the reason.
2. Keep the old name working for at least **one minor release**. Document the
   deprecation and replacement in a changelog fragment.
3. When removing the old name, update callers and tests. Add a new
   `changelog.d/<issue>.md` fragment with `<!-- bump: breaking -->` on the
   first line and a bullet describing the removal. Give concrete steps
   (old → new) under `## Migration:` in both the fragment and the PR body.

Link the issue in the PR body using `Refs` for partial work or `Closes` for
completion, followed by the issue number with `#`. The [release PR](../guides/releasing.md)
compiles the fragments and updates the version. Do not edit `CHANGELOG.md` or
bump the version by hand.

## Enforcement

**Release preparation** loads the current model and the latest released tag
with the same dependencies. It compares variable names, parameter paths and
HTTP routes. Removals require a `breaking` fragment. Additions raise a `patch`
to at least `minor`.

**The older snapshot test** (`openfisca_morocco/tests/test_api_surface.py`)
uses `openfisca_morocco/tests/api_surface.json`, not the latest release tag.
It allows additions and only rejects missing names if the recorded and current
`major.minor` versions match. Passing it does not establish compatibility.

Review response fields, types, units, periods and changes in meaning separately.
Broader contract checks are pending in
[#285](https://github.com/openfisca/openfisca-morocco/issues/285) and
[#286](https://github.com/openfisca/openfisca-morocco/issues/286).
