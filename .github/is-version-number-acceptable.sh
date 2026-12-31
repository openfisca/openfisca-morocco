#!/usr/bin/env bash
# Requires linked issue(s) for every PR and a valid changelog fragment for
# functional pull requests, or a versioned release pull request. Compares
# against the pull request merge base, not against unrelated repository state.
set -euo pipefail

if [[ "${GITHUB_REF:-}" == refs/heads/main ]]; then
  echo "No need for a version check on main."
  exit 0
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "$script_dir/.." && pwd)"
python_bin="${PYTHON_BIN:-python3}"
check_script="$repo_root/scripts/check_pr_fragments.py"
link_args=(--check-body)
if [[ -n "${GH_TOKEN:-}" ]]; then
  link_args+=(--verify-issues)
fi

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
  echo "::error::Unable to determine the pull request base revision." >&2
  exit 2
fi
if ! git rev-parse --verify --quiet "$base^{commit}" >/dev/null 2>&1; then
  echo "::error::Pull request base revision '$base' does not exist." >&2
  exit 2
fi
if ! merge_base=$(git merge-base "$base" HEAD); then
  echo "::error::No merge base between '$base' and HEAD." >&2
  exit 2
fi

changed_files=$(RELEASE_BASE_SHA="$merge_base" bash "$script_dir/has-functional-changes.sh")
if [[ -z "$changed_files" ]]; then
  echo "No functional changes detected; checking the linked issue only."
  "$python_bin" "$check_script" --issue-only "${link_args[@]}"
  exit $?
fi

# The issue rule applies to every pull request, including docs and bot PRs.
"$python_bin" "$check_script" --issue-only "${link_args[@]}"

current_version=$(grep -m1 '^version =' pyproject.toml | cut -d '"' -f 2)
base_version=$(git show "$merge_base:pyproject.toml" | grep -m1 '^version =' | cut -d '"' -f 2)
if [[ -z "$current_version" || -z "$base_version" ]]; then
  echo "::error::Cannot read the version from pyproject.toml." >&2
  exit 2
fi

if [[ "$current_version" != "$base_version" ]]; then
  if ! grep -qx 'CHANGELOG\.md' <<<"$changed_files"; then
    echo "::error::pyproject.toml version changed from $base_version to $current_version, so CHANGELOG.md must be updated." >&2
    exit 2
  fi
  "$python_bin" "$check_script" --check-body --release-base "$merge_base"
  exit 0
fi
if grep -qx 'CHANGELOG\.md' <<<"$changed_files"; then
  echo 'Only a release PR may edit CHANGELOG.md.' >&2
  exit 2
fi

mapfile -t fragments < <(
  git diff --no-renames --name-only --diff-filter=A "$merge_base" HEAD -- changelog.d \
    | grep -E '^changelog\.d/[^/]+\.md$' \
    | grep -iv '^changelog\.d/readme\.md$' || true
)
if [[ ${#fragments[@]} -eq 0 ]]; then
  echo "::error::No changelog fragment found for functional changes. Add changelog.d/<issue>.md with a first-line <!-- bump: ... --> marker." >&2
  exit 2
fi

mapfile -t all_fragments < <(grep -E '^changelog\.d/[^/]+\.md$' <<<"$changed_files")
"$python_bin" "$check_script" --check-body "${all_fragments[@]}"
echo "Batched PR with valid changelog fragment: OK."
