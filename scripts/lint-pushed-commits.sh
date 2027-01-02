#!/usr/bin/env bash
# Lint the non-merge commits of a push, choosing the commitlint config by author.
# Usage: lint-pushed-commits.sh <base-sha> <head-sha>
#
# A push to main has no pull request author, and it can mix commits by people
# with Dependabot's, whose generated lines are longer than people may write.
set -euo pipefail

base="${1:-}"
head="${2:-HEAD}"

if [ -n "${base}" ] && git cat-file -e "${base}^{commit}" 2>/dev/null; then
  commits="$(git rev-list --reverse --no-merges "${base}..${head}")"
else
  echo "INFO: no valid base sha; linting only ${head}"
  commits="$(git rev-parse "${head}")"
fi

failed=0
while IFS= read -r sha; do
  [ -n "${sha}" ] || continue
  config="commitlint.config.mjs"
  if [ "$(git show -s --format=%an "${sha}")" = "dependabot[bot]" ]; then
    config="commitlint.dependabot.config.mjs"
  fi
  echo "${config}: $(git show -s --format='%h %s' "${sha}")"
  git show -s --format=%B "${sha}" \
    | bun ./node_modules/@commitlint/cli/cli.js --config "${config}" || failed=1
done <<< "${commits}"

exit "${failed}"
