<!--
Title: [tier N] type(scope): summary
Use the highest applicable review tier (1, 2 or 3) and reclassify the final diff.
Reviewers check the title and tier. CI verifies plain-text Refs or Closes issue numbers on every PR.
-->

## Linked issue

<!-- Every PR, including docs, bot and release PRs, needs a real issue first.
Write Closes followed by # and the issue number in plain text only if this PR completes it.
For partial work, use Refs instead. Don't link the parent in Development: that can close it.
If formal linkage is needed, close a separate issue for the completed slice.
Release PRs: use Refs for each contributing issue. A URL alone or a placeholder won't do.
-->

## Impact

- Change and reason:
- Affected paths and exact periods (before → after):
- Compatibility and limitations:

## Tests

- Commands run and results:
- CI status and untested items:

## Migration:

<!-- For breaking changes, give concrete steps here and under ## Migration: in the fragment. -->

## Tier 2 quotations

<!-- Tier 2 source or date corrections: quote the operative provision and the relevant entry-into-force provision from the official Bulletin officiel, each with a direct official PDF link ending in #page=N immediately beside the quote. Otherwise write "Not applicable". -->

## Changelog

- Feature or fix PRs: add `changelog.d/<issue>.md` with `<!-- bump: patch -->`, `<!-- bump: minor -->` or `<!-- bump: breaking -->` on the first line and a bullet below. Do not edit `CHANGELOG.md` or bump the version by hand.
- Release PRs: title `[tier 3] chore(release): prepare X.Y.Z`, link every contributing issue, and wait for explicit maintainer approval.
