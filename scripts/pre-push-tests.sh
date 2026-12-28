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

resolve_base_ref() {
    local candidate
    if candidate="$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null)" \
        && [ -n "$candidate" ] \
        && git rev-parse --verify --quiet "${candidate}^{commit}" >/dev/null 2>&1; then
        printf '%s\n' "$candidate"
        return 0
    fi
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

if base="$(resolve_base_ref)"; then
    if mb="$(git merge-base "$base" HEAD 2>/dev/null)" && [ -n "$mb" ]; then
        changed="$(git diff --no-renames --name-only "${mb}..HEAD" 2>/dev/null || true)"
        if [ -n "$changed" ] && is_strict_docs_only "$changed"; then
            echo "[pre-push-tests] SKIP: docs-only diff (${base} ${mb:0:7}..HEAD)"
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
