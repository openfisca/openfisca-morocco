# Contributing

Thank you for wanting to contribute to OpenFisca Morocco! :smiley:

This file is the contributor policy for the repository.
[CONTRIBUTING.fr.md](https://github.com/openfisca/openfisca-morocco/blob/main/CONTRIBUTING.fr.md)
is its French translation; the English file is the reference if they differ. The
documentation site includes both files on its contributing pages.

TL;DR: open an issue first, follow [GitHub Flow](https://guides.github.com/introduction/flow/)
and [SemVer](http://semver.org/), prefix issue and pull request titles with
`[tier N]`, link the issue in the pull request body, and add a changelog
fragment when you change functional files.

## Start with an issue

Find or open an issue before every pull request, including release pull requests.

- Issue and pull request titles use `[tier N] type(scope): summary`. Use the
  highest applicable tier (see [Review tiers](#review-tiers)); on an issue the
  tier is provisional and a reviewer may reclassify it. In the issue forms,
  replace `N` with the provisional tier and `scope` with the affected area.
- Common `type` values are `fix`, `feat`, `docs`, `refactor`, `test` and
  `chore`, for example `[tier 2] fix(ir): correct the 2025 family deduction date`.
- The tier describes review depth only. It is not the release version bump; see
  [Release version and changelog](#release-version-and-changelog).
- Reviewers check the title and tier. On every pull request, CI uses `GH_TOKEN`
  to verify that plain-text `Refs` or `Closes` references point to real GitHub
  issues, not pull requests.

## Pull requests

We follow the [GitHub Flow](https://guides.github.com/introduction/flow/): all
code contributions are submitted via a pull request towards the `main` branch.

Opening a Pull Request means you want that code to be merged. If you want to
only discuss it, send a link to your branch along with your questions through
whichever communication channel you prefer.

### Linked issue

Every pull request, including documentation, release and bot pull requests,
must reference an actual issue in its body. Write the reference as plain text
with the actual issue number, outside code spans: `Refs #123` or
`Closes #123`. Replace the example number with the real issue number. A URL
alone, a pull request number or a placeholder such as `#N` does not count.

- Use `Closes #123` only when the pull request completes the issue.
- For partial work, write `Refs #123` in the body only. Do not add the issue in
  the Development sidebar: manual Development linkage can also close the issue
  on merge.
- If formal linkage is required for partial work, open a dedicated slice issue
  that the pull request completes (`Closes #124`) and reference the parent issue
  with `Refs #123`.
- Release pull requests reference every contributing issue with plain `Refs`
  references and never re-close work that another pull request already closed.

### Review tiers

Every pull request is classified into one of three tiers in its title.
Reclassify the final diff before review and keep the highest applicable tier.

| Tier | Scope | Merge condition |
| --- | --- | --- |
| 1 | Non-substantive changes such as formatting or prose, with no legal, calculation, interface or dependency change | 48 hours without objection |
| 2 | Source or date corrections that match the quoted official text exactly | 72 hours without objection and a reviewer ping |
| 3 | Computation or interface changes, new parameters, dependency changes or anything requiring interpretation | Explicit maintainer approval, with no timeout |

The waiting period starts when the pull request is ready for review, a review
has been requested and the required CI is green. Recheck all three on the
current head before asking for merge. Waiting-period timers in Tiers 1 and 2
are available only to authorised human collaborators; timer expiry is not
explicit approval and does not replace peer review.

For a Tier 2 correction, quote the operative provision and the relevant
entry-into-force provision from the official *Bulletin officiel*, with a
direct official PDF link ending in `#page=N` beside each quote.

After five clean pull requests in a tier, the delay for the next tier may be
halved only with human confirmation. Tier 3 is never waived: it always requires
explicit maintainer approval, with no timeout. Any objection returns the change
to review-first handling. Maintainers approve and merge pull requests. Agents
may not approve, merge or publish; merging an approved release pull request
triggers the automated CD workflow that publishes the release.

### Peer review

All pull requests must be reviewed by someone other than their author. There is
no self-review or self-approval exception. Peer review is separate from the waiting-period
timers and from explicit approval.

To help reviewers, add a **clear text explanation** of your changes using the
pull request template: linked issue, impact, tests and, for breaking changes,
migration steps. Run the checks you report (for example `make test` and
`uv run pre-commit run --all-files`) and record the commands and results.

In case of breaking changes, you **must** give migration instructions under a
`## Migration:` heading in the pull request body and in the
`changelog.d/<issue>.md` fragment. State what was deprecated, what changed, and
the concrete steps users need to adapt their code to the new version.

## Release version and changelog

We follow the semantic versioning spec: API compatibility determines the release
version, independently of the review tier.

- `patch`: fix or improve an existing calculation.
- `minor`: add a variable or another backward-compatible capability.
- `breaking`: rename or remove a variable or change an interface. (In 0.x
  releases a breaking change may be released as a minor bump; record the intent
  in the fragment marker.)

### Changelog fragments

Do not edit `CHANGELOG.md` or bump `pyproject.toml` by hand in a feature or fix
pull request.

Each feature or fix pull request adds `changelog.d/<issue>.md`. The first line
is a bump marker, `<!-- bump: patch -->`, `<!-- bump: minor -->` or
`<!-- bump: breaking -->`; the following lines are bullets describing the
change from a user perspective:

```markdown
<!-- bump: patch -->
- **Category**: concise description of the change (#123).
```

Include affected periods with day boundaries (`from 01/01/2017`, not
`from 2017`) and the affected areas as relative paths to the changed files
without the `.py` extension. Add a separate bullet for each distinct change in
one pull request.

A breaking change uses `<!-- bump: breaking -->` and requires migration
instructions under a `## Migration:` heading in both the fragment and the pull
request body.

### Release pull requests

A release pull request is generated with the title
`[tier 3] chore(release): prepare X.Y.Z`. Its body references every
contributing issue with plain `Refs` references and never re-closes work that
another pull request already closed. It is reviewed under Tier 3 and requires
explicit maintainer approval; merging the approved release pull request
triggers the automated CD workflow that publishes the release. No agent may
approve, merge or publish. See
[changelog.d/README.md](https://github.com/openfisca/openfisca-morocco/blob/main/changelog.d/README.md)
for the fragment and release tooling.
