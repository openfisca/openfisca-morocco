# Changelog fragments

Open an issue first. Add one short Markdown file per feature or fix pull
request in this directory, named after the issue: `changelog.d/<issue>.md` (for
example `changelog.d/223.md`). Do not edit `CHANGELOG.md` and do not bump
`pyproject.toml` by hand.

The first line is a bump marker: `<!-- bump: patch -->`, `<!-- bump: minor -->`
or `<!-- bump: breaking -->`. Following lines are one bullet per change:

```markdown
<!-- bump: patch -->
- **Category**: concise description of the change (#123).
```

Breaking fragments must also carry a migration note in the fragment and in the
pull request body under a `Migration:` heading:

```markdown
<!-- bump: breaking -->
- **Category**: concise description of the change (#123).

## Migration:

Replace `old_name` with `new_name` in calls and stored inputs.
```

Feature and fix PRs add a fragment when they change functional files and link
the contributing issue in the pull request body with `Refs #123` for partial
work or `Closes #123` for completed work (replace 123). Release
PRs (`[tier 3] chore(release): prepare X.Y.Z`) compile existing fragments and
do not add one. The bump marker records the intended release increment; it does
not replace a SemVer judgement in review.

`Prepare release pull request` compiles the pending fragments using
`scripts/cut_release.py`; to preview the file changes in a disposable checkout:

```bash
uv run python scripts/cut_release.py <new-version>
```

That script compiles all fragments into `CHANGELOG.md`, removes the consumed
files, bumps `pyproject.toml` / `CITATION.cff`, and refreshes `uv.lock`.
