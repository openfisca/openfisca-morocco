#!/usr/bin/env bash
# Lists functional files changed between the pull request merge base and HEAD.
# Prints only paths on stdout; diagnostics go to stderr.
set -euo pipefail

base="${RELEASE_BASE_SHA:-${GITHUB_BASE_SHA:-}}"
if [[ -z "$base" ]]; then
  ref="${RELEASE_BASE_REF:-${GITHUB_BASE_REF:-main}}"
  for candidate in "origin/$ref" "$ref" "refs/remotes/origin/$ref"; do
    if git rev-parse --verify --quiet "$candidate^{commit}" >/dev/null 2>&1; then
      base="$candidate"
      break
    fi
  done
fi
if [[ -z "$base" ]]; then
  echo "No base revision available to compare against." >&2
  exit 2
fi
if ! git rev-parse --verify --quiet "$base^{commit}" >/dev/null 2>&1; then
  echo "Base revision '$base' does not exist." >&2
  exit 2
fi
merge_base=$(git merge-base "$base" HEAD)
git diff --name-only --no-renames "$merge_base" HEAD -- . \
  ':(exclude)README*.md' ':(exclude)CONTRIBUTING*.md' ':(exclude)Makefile' \
  ':(exclude).gitignore' ':(exclude).github/*' ':(exclude)docs/*' \
  ':(exclude)changelog.d/README.md'
