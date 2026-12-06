#!/usr/bin/env bash
# Reject newly added files over 1 MB outside docs/assets/.
# Reads BASE_SHA and HEAD_SHA from the environment (defaulting HEAD_SHA to HEAD).
set -euo pipefail

BASE_SHA="${BASE_SHA:-}"
HEAD_SHA="${HEAD_SHA:-HEAD}"
THRESHOLD_BYTES="${THRESHOLD_BYTES:-1048576}"
ALLOWLIST_PREFIX="${ALLOWLIST_PREFIX:-docs/assets/}"

if [ -z "${BASE_SHA}" ] \
    || [ "${BASE_SHA}" = "0000000000000000000000000000000000000000" ] \
    || ! git cat-file -e "${BASE_SHA}^{commit}" 2>/dev/null; then
  echo "INFO: no valid base sha; skipping large-file guard"
  exit 0
fi

failed=0
while IFS= read -r -d '' file; do
  [ -f "${file}" ] || continue
  case "${file}" in
    "${ALLOWLIST_PREFIX}"*) continue ;;
  esac
  size="$(wc -c < "${file}" | tr -d ' ')"
  if [ "${size}" -gt "${THRESHOLD_BYTES}" ]; then
    echo "FAIL: ${file} is ${size} bytes (>${THRESHOLD_BYTES}); not under ${ALLOWLIST_PREFIX}"
    failed=1
  fi
done < <(git diff -z --name-only --diff-filter=A "${BASE_SHA}...${HEAD_SHA}" || true)

if [ "${failed}" -ne 0 ]; then
  echo ""
  echo "Add the file under ${ALLOWLIST_PREFIX} if intentional, or remove it from the PR."
  exit 1
fi

echo "PASS: no new files over ${THRESHOLD_BYTES} bytes outside ${ALLOWLIST_PREFIX}"
