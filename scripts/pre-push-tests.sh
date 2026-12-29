#!/usr/bin/env bash
# Outer-loop pre-push regression test runner (lefthook pre-push `test` job).
#
# Runs the full non-live pytest suite (`-m "not live" -n auto`) using the
# already-synced `.venv` (`uv run --no-sync`) to avoid concurrent `.venv`
# mutations under lefthook's parallel checks group.
#
# Escape hatches (both keep `gitleaks-range` active):
#   - `PLBP_PREPUSH_TESTS=0 git push`   (Template Press rewrites `PLBP_` prefix)
#   - `LEFTHOOK_EXCLUDE=test git push`

set -euo pipefail

if [ "${PLBP_PREPUSH_TESTS:-1}" = "0" ]; then
    echo "[pre-push-tests] SKIP: disabled via PLBP_PREPUSH_TESTS=0"
    exit 0
fi

is_strict_docs_only() {
    local files="$1"
    [ -n "$files" ] || return 1
    local f
    while IFS= read -r f; do
        [ -n "$f" ] || continue
        case "$f" in
            README.md|CONTRIBUTORS.md|docs/api/openapi.json) return 1 ;;
            plugins/*|press/*|.claude/*|.agents/*) return 1 ;;
            docs/*|assets/*|.vscode/*|.cursor/*|.windsurf/*|*.md|LICENSE|.github/ISSUE_TEMPLATE/*) ;;
            *) return 1 ;;
        esac
    done <<< "$files"
    return 0
}

resolve_default_base() {
    local candidate
    if candidate="$(git symbolic-ref --quiet refs/remotes/origin/HEAD 2>/dev/null)" \
        && [ -n "$candidate" ] \
        && git rev-parse --verify --quiet "${candidate}^{commit}" >/dev/null 2>&1; then
        printf '%s\n' "${candidate#refs/remotes/}"
        return 0
    fi
    for candidate in origin/main main; do
        if git rev-parse --verify --quiet "${candidate}^{commit}" >/dev/null 2>&1; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    return 1
}

is_zero_oid() {
    [[ "$1" =~ ^0+$ ]]
}

check_ref_update_docs_only() {
    local local_oid="$1"
    local remote_oid="$2"
    local base_ref mb changed

    git rev-parse --verify --quiet "${local_oid}^{commit}" >/dev/null 2>&1 || return 1

    if ! is_zero_oid "$remote_oid"; then
        git rev-parse --verify --quiet "${remote_oid}^{commit}" >/dev/null 2>&1 || return 1
        mb="$(git merge-base "$remote_oid" "$local_oid" 2>/dev/null)" || return 1
    else
        base_ref="$(resolve_default_base)" || return 1
        mb="$(git merge-base "$base_ref" "$local_oid" 2>/dev/null)" || return 1
    fi

    [ -n "$mb" ] || return 1
    changed="$(git diff --no-renames --name-only "${mb}..${local_oid}" 2>/dev/null)" || return 1
    [ -n "$changed" ] && is_strict_docs_only "$changed"
}

# Inspect every pushed ref from Git's pre-push stdin protocol:
#   <local_ref> <local_oid> <remote_ref> <remote_oid>
# Skip only when stdin provides pushed refs and every non-deletion update is
# verified strictly docs-only. Interactive TTY / manual `--force` runs without
# piped ref lines fail closed without blocking on stdin.
if [ ! -t 0 ]; then
    lines=0
    non_delete_updates=0
    all_docs_only=1
    while IFS=' ' read -r local_ref local_oid remote_ref remote_oid _rest || [ -n "${local_ref:-}" ]; do
        [ -n "${local_ref:-}" ] || continue
        lines=$((lines + 1))
        if [ -z "${local_oid:-}" ] || [ -z "${remote_ref:-}" ] || [ -z "${remote_oid:-}" ]; then
            all_docs_only=0
            continue
        fi
        if is_zero_oid "$local_oid"; then
            continue
        fi
        non_delete_updates=$((non_delete_updates + 1))
        if [ "$all_docs_only" -eq 1 ] && ! check_ref_update_docs_only "$local_oid" "$remote_oid"; then
            all_docs_only=0
        fi
    done

    if [ "$lines" -gt 0 ]; then
        if [ "$non_delete_updates" -eq 0 ]; then
            echo "[pre-push-tests] SKIP: ref deletion only (no commits pushed)"
            exit 0
        fi
        if [ "$all_docs_only" -eq 1 ]; then
            echo "[pre-push-tests] SKIP: docs-only push (${non_delete_updates} ref(s))"
            exit 0
        fi
    fi
fi

# Scrub Git's repository-binding env vars (GIT_DIR, GIT_WORK_TREE,
# GIT_INDEX_FILE, etc.) exported by `git push` so nested `git init` /
# `git commit` calls inside pytest temp-repo tests never target or mutate
# the real repository or race with parallel `press verify`.
while IFS= read -r git_var; do
    [ -n "$git_var" ] && unset "$git_var"
done < <(git rev-parse --local-env-vars)

echo '[pre-push-tests] Running full non-live suite (-m "not live" -n auto)...'
exec uv run --no-sync pytest -m "not live" -n auto -q --tb=short --no-header
