# Copyright (c) 2026, Steve Morin
#
# Permission is hereby granted, free of charge, to any person obtaining a copy of
# this software and associated documentation files (the "Software"), to deal in
# the Software without restriction, including without limitation the rights to
# use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
# the Software, and to permit persons to whom the Software is furnished to do so,
# subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
# FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
# COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
# IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
# CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

"""Diff-based selective test runner for the inner dev loop (``just test-changed``).

Resolves changed files from the working tree (staged + unstaged + untracked vs
``HEAD``), falling back on a clean tree to ``<merge-base>..HEAD`` against the
default branch (``refs/remotes/origin/HEAD`` -> ``origin/main`` -> ``main``), or
an explicit ``[base]`` ref. Uses ``pytest-impacted`` (accelerated by
``pytest-impacted-rs``) for static Python AST import-graph impact analysis,
explicit path routing for non-Python ``tests/meta/`` contract tests, docs-only
fast-skipping, and adaptive ``-n auto`` parallelism.
"""

from __future__ import annotations

import fnmatch
import logging
import os
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARALLEL_FILE_THRESHOLD = 10
PYTEST_NO_TESTS_COLLECTED = 5

#: Files whose modification invalidates the entire test suite (fail closed).
GLOBAL_FALLBACK_PATHS: frozenset[str] = frozenset(
    {
        "pyproject.toml",
        "uv.lock",
        "tests/conftest.py",
        "conftest.py",
        "pytest.ini",
        ".pytest.ini",
        "pytest.toml",
        ".pytest.toml",
        "tox.ini",
        "setup.py",
        "setup.cfg",
    }
)

#: Non-Python / script -> contract test routing (filtered to existing files for
#: Template Press fork safety when blueprint-only meta-tests are removed).
META_FILE_MAP: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "Justfile",
        (
            "tests/meta/test_justfile.py",
            "tests/meta/test_check_gate.py",
            "tests/meta/test_pre_push_hook.py",
        ),
    ),
    (
        "lefthook.yml",
        (
            "tests/meta/test_pre_push_hook.py",
            "tests/meta/test_check_gate.py",
        ),
    ),
    ("Makefile", ("tests/meta/test_check_gate.py",)),
    ("tach.toml", ("tests/meta/test_library_boundaries.py",)),
    ("scripts/check_api_compat.py", ("tests/meta/test_library_boundaries.py",)),
    ("docs/api/openapi.json", ("tests/web/test_openapi_snapshot.py",)),
    ("scripts/export_openapi.py", ("tests/web/test_openapi_snapshot.py",)),
    ("tests/cli/__snapshots__/*", ("tests/cli/test_help_snapshots.py",)),
    ("scripts/guard.sh", ("tests/test_guard.py",)),
    ("scripts/test_changed.py", ("tests/meta/test_test_changed.py",)),
    ("scripts/pre-push-tests.sh", ("tests/meta/test_pre_push_hook.py",)),
    ("scripts/run-release-tests.sh", ("tests/meta/test_check_gate.py",)),
    ("scripts/ci-run-parallel.sh", ("tests/meta/test_ci_observability.py",)),
    ("scripts/ci_step_summary.py", ("tests/meta/test_ci_observability.py",)),
    ("scripts/install-bun.sh", ("tests/meta/test_bun_regeneration.py",)),
    ("scripts/regen-bun-lock.*", ("tests/meta/test_bun_regeneration.py",)),
    (".bun-version", ("tests/meta/test_bun_regeneration.py",)),
    ("bun.lock", ("tests/meta/test_bun_regeneration.py",)),
    ("scripts/publish_container.py", ("tests/meta/test_publish_container.py",)),
    ("Dockerfile", ("tests/meta/test_publish_container.py",)),
    (".dockerignore", ("tests/meta/test_publish_container.py",)),
    (
        "scripts/reset_release_history.py",
        ("tests/meta/test_reset_release_history.py",),
    ),
    (
        "release-please-config.json",
        (
            "tests/meta/test_reset_release_history.py",
            "tests/meta/test_version_consistency.py",
        ),
    ),
    (
        ".release-please-manifest.json",
        ("tests/meta/test_version_consistency.py",),
    ),
    (
        ".github/workflows/ci.yml",
        (
            "tests/meta/test_ci_change_detection.py",
            "tests/meta/test_release_generation.py",
        ),
    ),
    (".github/workflows/audit-triage.yml", ("tests/meta/test_audit_triage.py",)),
    (".github/muse-audit-triage/*", ("tests/meta/test_audit_triage.py",)),
    (".github/scripts/muse_audit_triage.py", ("tests/meta/test_audit_triage.py",)),
    (
        ".github/workflows/claude-code-review.yml",
        ("tests/meta/test_claude_review_workflow.py",),
    ),
    (
        ".github/workflows/codeql.yml",
        ("tests/meta/test_security_workflow_visibility.py",),
    ),
    (
        ".github/workflows/dependency-review.yml",
        ("tests/meta/test_security_workflow_visibility.py",),
    ),
    (
        ".github/workflows/update-contributors.yml",
        ("tests/meta/test_contributors_workflow.py",),
    ),
    (
        "scripts/update_contributors.py",
        ("tests/meta/test_contributors_workflow.py",),
    ),
    (
        ".contributors.jsonl",
        (
            "tests/meta/test_contributors_state.py",
            "tests/meta/test_contributors_render.py",
        ),
    ),
    (
        ".contributors.yml",
        (
            "tests/meta/test_contributors_state.py",
            "tests/meta/test_contributors_render.py",
        ),
    ),
    ("CONTRIBUTORS.md", ("tests/meta/test_contributors_render.py",)),
    (
        ".claude/skills/new-python-project/*",
        ("tests/meta/test_bootstrap_skill.py",),
    ),
    (".agents/plugins/*", ("tests/meta/test_codex_astral_plugin.py",)),
    ("plugins/astral/*", ("tests/meta/test_codex_astral_plugin.py",)),
    (
        "press/*",
        (
            "tests/test_guard.py",
            "tests/meta/test_ci_change_detection.py",
        ),
    ),
)

#: Prefixes whose unmapped non-doc files fail closed to meta-tests rather than
#: silently skipping.
META_FALLBACK_PREFIXES: tuple[str, ...] = (
    ".github/",
    "scripts/",
    "press/",
    ".claude/",
    ".agents/",
    "plugins/",
)


@dataclass(frozen=True)
class DiffScope:
    """Resolved git diff scope and changed file list."""

    label: str
    changed_files: tuple[str, ...]
    full_fallback_reason: str | None = None


@dataclass(frozen=True)
class SelectionPlan:
    """Outcome of TIA resolution: skip, targeted files, or full fallback."""

    scope_label: str
    changed_count: int
    test_files: tuple[str, ...]
    full_fallback_reason: str | None = None
    skip_reason: str | None = None


def _exe(name: str) -> str:
    resolved = shutil.which(name)
    if resolved is None:
        raise FileNotFoundError(f"required executable not found on PATH: {name}")
    return resolved


def _git(*args: str, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - explicit local git invocation
        [_exe("git"), *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )


def _split_nul_paths(raw: str) -> list[str]:
    return [p.replace("\\", "/") for p in raw.split("\0") if p]


def _peeled_commit(ref: str, *, root: Path = ROOT) -> str | None:
    res = _git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", cwd=root)
    if res.returncode != 0:
        return None
    sha = res.stdout.strip()
    return sha or None


def _merge_base(base_ref: str, *, root: Path = ROOT) -> str | None:
    res = _git("merge-base", base_ref, "HEAD", cwd=root)
    if res.returncode != 0:
        return None
    sha = res.stdout.strip()
    return sha or None


def resolve_default_base(*, root: Path = ROOT) -> str | None:
    """Resolve the repository default base ref: origin/HEAD -> origin/main -> main."""
    sym = _git("symbolic-ref", "--quiet", "refs/remotes/origin/HEAD", cwd=root)
    if sym.returncode == 0:
        target = sym.stdout.strip()
        if target and _peeled_commit(target, root=root) is not None:
            return target.removeprefix("refs/remotes/")
    for candidate in ("origin/main", "main"):
        if _peeled_commit(candidate, root=root) is not None:
            return candidate
    return None


class GitQueryError(RuntimeError):
    """Raised when a git query fails and diff scope must fail closed."""


def _run_git_checked(*args: str, cwd: Path) -> str:
    res = _git(*args, cwd=cwd)
    if res.returncode != 0:
        detail = (res.stderr or res.stdout).strip() or f"exit {res.returncode}"
        raise GitQueryError(f"git {args[0]} failed ({detail})")
    return res.stdout


def working_tree_changes(*, root: Path = ROOT) -> list[str]:
    """Return sorted POSIX paths for staged, unstaged, and untracked files."""
    paths: set[str] = set()
    staged = _run_git_checked(
        "diff", "--cached", "--no-renames", "--name-only", "-z", cwd=root
    )
    paths.update(_split_nul_paths(staged))
    unstaged = _run_git_checked("diff", "--no-renames", "--name-only", "-z", cwd=root)
    paths.update(_split_nul_paths(unstaged))
    untracked = _run_git_checked(
        "ls-files", "--others", "--exclude-standard", "-z", cwd=root
    )
    paths.update(_split_nul_paths(untracked))
    return sorted(paths)


def _committed_diff(merge_base_sha: str, *, root: Path = ROOT) -> list[str]:
    out = _run_git_checked(
        "diff",
        "--no-renames",
        "--name-only",
        "-z",
        f"{merge_base_sha}..HEAD",
        cwd=root,
    )
    return sorted(set(_split_nul_paths(out)))


def resolve_diff_scope(base: str | None = None, *, root: Path = ROOT) -> DiffScope:
    """Resolve the active diff scope and changed files per the Two-Loop Contract."""
    if _git("rev-parse", "--git-dir", cwd=root).returncode != 0:
        return DiffScope(
            label="non-git",
            changed_files=(),
            full_fallback_reason="not a git repository",
        )

    if base is not None and _peeled_commit(base, root=root) is None:
        raise ValueError(f"base ref not found: {base!r}")

    try:
        wt_files = working_tree_changes(root=root)
    except GitQueryError as err:
        return DiffScope(
            label=f"base={base}" if base is not None else "working-tree",
            changed_files=(),
            full_fallback_reason=str(err),
        )

    if base is not None:
        mb = _merge_base(base, root=root)
        if mb is None:
            return DiffScope(
                label=f"base={base}",
                changed_files=tuple(wt_files),
                full_fallback_reason=f"no merge-base with {base} (shallow/unrelated)",
            )
        try:
            committed = _committed_diff(mb, root=root)
        except GitQueryError as err:
            return DiffScope(
                label=f"base={base}",
                changed_files=tuple(wt_files),
                full_fallback_reason=str(err),
            )
        combined = sorted(set(committed) | set(wt_files))
        suffix = f"{mb[:7]}..working-tree" if wt_files else f"{mb[:7]}..HEAD"
        return DiffScope(label=f"base={base} ({suffix})", changed_files=tuple(combined))

    if wt_files:
        return DiffScope(
            label="working-tree+untracked (vs HEAD)",
            changed_files=tuple(wt_files),
        )

    default_base = resolve_default_base(root=root)
    if default_base is None:
        return DiffScope(
            label="clean-tree",
            changed_files=(),
            full_fallback_reason="no base ref found (origin/HEAD, origin/main, main)",
        )

    mb = _merge_base(default_base, root=root)
    if mb is None:
        return DiffScope(
            label=f"clean-tree ({default_base})",
            changed_files=(),
            full_fallback_reason=(
                f"no merge-base with {default_base} (shallow/unrelated)"
            ),
        )

    try:
        committed = _committed_diff(mb, root=root)
    except GitQueryError as err:
        return DiffScope(
            label=f"clean-tree ({default_base})",
            changed_files=(),
            full_fallback_reason=str(err),
        )
    return DiffScope(
        label=f"clean-tree ({default_base} {mb[:7]}..HEAD)",
        changed_files=tuple(committed),
    )


def _match_glob(path: str, pattern: str) -> bool:
    if pattern.endswith("/*"):
        prefix = pattern[:-1]
        return path.startswith(prefix)
    return fnmatch.fnmatch(path, pattern)


def is_docs_only_path(path: str) -> bool:
    """Return True when a path affects docs/editor metadata only (never unit tests)."""
    if path in {"docs/api/openapi.json", "CONTRIBUTORS.md"}:
        return False
    if path.startswith(("plugins/", "press/", ".claude/", ".agents/")):
        return False
    if path in {"README.md", "LICENSE"}:
        return True
    if path.startswith(
        (
            "docs/",
            "assets/",
            ".vscode/",
            ".cursor/",
            ".windsurf/",
            ".github/ISSUE_TEMPLATE/",
        )
    ):
        return True
    return path.endswith(".md") and "/" not in path


def discover_package_relpath(*, root: Path = ROOT) -> str:
    """Discover the source package path dynamically for Template Press safety."""
    pyproject_path = root / "pyproject.toml"
    if pyproject_path.is_file():
        data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
        build_cfg = data.get("tool", {}).get("uv", {}).get("build-backend", {})
        mod_name = build_cfg.get("module-name")
        mod_root = build_cfg.get("module-root", "src")
        if isinstance(mod_name, str) and mod_name:
            candidate = f"{mod_root}/{mod_name}" if mod_root else mod_name
            if (root / candidate).is_dir():
                return candidate
    src_dir = root / "src"
    if src_dir.is_dir():
        for child in sorted(src_dir.iterdir()):
            if child.is_dir() and (child / "__init__.py").is_file():
                return f"src/{child.name}"
    raise FileNotFoundError(f"could not locate Python package under {root / 'src'}")


def _existing_meta_tests(*, root: Path = ROOT) -> list[str]:
    targets: list[str] = []
    meta_dir = root / "tests" / "meta"
    if meta_dir.is_dir():
        for p in sorted(meta_dir.glob("test_*.py")):
            targets.append(p.relative_to(root).as_posix())
    guard_test = root / "tests" / "test_guard.py"
    if guard_test.is_file():
        targets.append("tests/test_guard.py")
    return targets


def _is_test_py_file(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return (
        path.startswith("tests/") and name.startswith("test_") and name.endswith(".py")
    )


def _resolve_python_impacted(
    py_files: list[str],
    *,
    root: Path = ROOT,
) -> list[str]:
    """Use pytest-impacted (Rust-accelerated) to resolve impacted Python test files."""
    if not py_files:
        return []

    from pytest_impacted.graph import (
        link_changed_files,
        package_members,
        resolve_files_to_nodes,
    )
    from pytest_impacted.strategies import (
        CompositeImpactStrategy,
        cached_build_dep_tree,
        clear_dep_tree_cache,
        get_default_strategies,
        run_copy,
    )
    from pytest_impacted.traversal import (
        canonical_root,
        path_to_package_name,
        resolve_modules_to_files,
    )

    pkg_logger = logging.getLogger("pytest_impacted")
    prev_level = pkg_logger.level
    pkg_logger.setLevel(logging.ERROR)
    try:
        ns_module = discover_package_relpath(root=root)
        tests_dir = "tests" if (root / "tests").is_dir() else None
        tests_package = path_to_package_name(tests_dir) if tests_dir else None
        canon_root = canonical_root(root)

        clear_dep_tree_cache()
        cached = cached_build_dep_tree(
            ns_module,
            tests_package=tests_package,
            root_dir=canon_root,
            backend="auto",
        )
        dep_tree = run_copy(cached)
        link_changed_files(py_files, dep_tree, root_dir=canon_root)
        changed_modules = resolve_files_to_nodes(
            py_files, dep_tree, root_dir=canon_root
        )

        strategy = CompositeImpactStrategy(
            get_default_strategies(
                watch_dep_files=False,
                invalidate_all_patterns=(),
                conftest_imports=True,
            )
        )
        strategy.enrich_dep_tree(
            dep_tree,
            ns_module=ns_module,
            tests_package=tests_package,
            root_dir=canon_root,
        )
        changed_set = set(changed_modules)
        inside = [
            mod
            for mod in package_members(py_files, dep_tree, canon_root)
            if mod not in changed_set
        ]
        impacted_modules = changed_modules + inside

        strategy.setup(
            ns_module=ns_module,
            tests_package=tests_package,
            root_dir=canon_root,
            dep_tree=dep_tree,
        )
        try:
            impacted_test_modules = strategy.find_impacted_tests(
                changed_files=py_files,
                impacted_modules=impacted_modules,
                ns_module=ns_module,
                tests_package=tests_package,
                root_dir=canon_root,
                dep_tree=dep_tree,
            )
        finally:
            strategy.teardown()

        if not impacted_test_modules:
            return []

        from pytest_impacted.graph_keys import Node

        resolved_abs: list[str] = []
        unresolved: list[str] = []
        for mod in impacted_test_modules:
            node_path = dep_tree.nodes[mod].get(Node.PATH) if mod in dep_tree else None
            if isinstance(node_path, str) and node_path:
                resolved_abs.append(node_path)
            else:
                unresolved.append(mod)
        if unresolved:
            resolved_abs.extend(
                resolve_modules_to_files(
                    unresolved,
                    ns_module=ns_module,
                    tests_package=tests_package,
                    root_dir=canon_root,
                )
            )
        return sorted(
            {
                Path(os.path.relpath(f, canon_root)).as_posix()
                for f in resolved_abs
                if Path(f).is_file()
            }
        )
    finally:
        pkg_logger.setLevel(prev_level)


def plan_selection(
    scope: DiffScope,
    *,
    force_all: bool = False,
    root: Path = ROOT,
) -> SelectionPlan:
    """Map a resolved DiffScope to an actionable SelectionPlan."""
    changed = list(scope.changed_files)
    if force_all:
        return SelectionPlan(
            scope_label=scope.label,
            changed_count=len(changed),
            test_files=(),
            full_fallback_reason="--all requested",
        )
    if scope.full_fallback_reason is not None:
        return SelectionPlan(
            scope_label=scope.label,
            changed_count=len(changed),
            test_files=(),
            full_fallback_reason=scope.full_fallback_reason,
        )
    if not changed:
        return SelectionPlan(
            scope_label=scope.label,
            changed_count=0,
            test_files=(),
            skip_reason="no changed files",
        )
    if all(is_docs_only_path(p) for p in changed):
        return SelectionPlan(
            scope_label=scope.label,
            changed_count=len(changed),
            test_files=(),
            skip_reason="docs-only diff",
        )

    for path in changed:
        if path in GLOBAL_FALLBACK_PATHS:
            return SelectionPlan(
                scope_label=scope.label,
                changed_count=len(changed),
                test_files=(),
                full_fallback_reason=f"global config changed: {path}",
            )

    selected: set[str] = set()
    py_for_graph: list[str] = []

    try:
        pkg_prefix: str | None = f"{discover_package_relpath(root=root)}/"
    except FileNotFoundError:
        pkg_prefix = None
    boundary_test = "tests/meta/test_library_boundaries.py"
    has_boundary_test = (root / boundary_test).is_file()

    for path in changed:
        if is_docs_only_path(path):
            continue

        matched_meta = False
        for pattern, targets in META_FILE_MAP:
            if _match_glob(path, pattern):
                matched_meta = True
                for target in targets:
                    if (root / target).is_file():
                        selected.add(target)

        if path.endswith(".py"):
            # Boundary tests scan package .py files via rglob() rather than imports,
            # so unimported/new package modules must still trigger them.
            if (
                has_boundary_test
                and pkg_prefix is not None
                and path.startswith(pkg_prefix)
            ):
                selected.add(boundary_test)
            # Any changed/deleted subdir conftest.py impacts all tests beneath it.
            if path.startswith("tests/") and path.endswith("/conftest.py"):
                subdir = root / Path(path).parent
                if subdir.is_dir():
                    for tf in subdir.rglob("test_*.py"):
                        selected.add(tf.relative_to(root).as_posix())
            if _is_test_py_file(path) and (root / path).is_file():
                selected.add(path)
            if not matched_meta or path.startswith(("src/", "tests/")):
                py_for_graph.append(path)
            continue

        if not matched_meta:
            if path.startswith(META_FALLBACK_PREFIXES):
                selected.update(_existing_meta_tests(root=root))
            else:
                return SelectionPlan(
                    scope_label=scope.label,
                    changed_count=len(changed),
                    test_files=(),
                    full_fallback_reason=f"unmapped non-doc file changed: {path}",
                )

    if py_for_graph:
        selected.update(_resolve_python_impacted(py_for_graph, root=root))

    existing_selected = tuple(sorted(p for p in selected if (root / p).is_file()))
    if not existing_selected:
        return SelectionPlan(
            scope_label=scope.label,
            changed_count=len(changed),
            test_files=(),
            skip_reason="no impacted test files",
        )
    return SelectionPlan(
        scope_label=scope.label,
        changed_count=len(changed),
        test_files=existing_selected,
    )


def _has_xdist_flag(pytest_args: list[str]) -> bool:
    for arg in pytest_args:
        if arg == "-n" or arg.startswith(("-n", "--numprocesses")):
            return True
    return False


def _has_user_filter_flag(pytest_args: list[str]) -> bool:
    """Return True when the caller passed explicit pytest selection filters."""
    for arg in pytest_args:
        if arg in {"-k", "-m", "--keyword", "--markexpr"}:
            return True
        if arg.startswith(("-k", "-m", "--keyword=", "--markexpr=")):
            return True
    return False


def build_pytest_command(
    plan: SelectionPlan,
    extra_pytest_args: list[str],
    *,
    python_exe: str = sys.executable,
) -> tuple[list[str], str]:
    """Build the pytest command and execution mode label."""
    cmd = [python_exe, "-m", "pytest", "-q", "--tb=short", "--no-header"]
    use_parallel = (
        plan.full_fallback_reason is not None
        or len(plan.test_files) >= PARALLEL_FILE_THRESHOLD
    )
    if use_parallel and not _has_xdist_flag(extra_pytest_args):
        cmd.extend(["-n", "auto"])
        mode = "-n auto"
    elif _has_xdist_flag(extra_pytest_args):
        mode = "custom-xdist"
    else:
        mode = "sequential"
    cmd.extend(extra_pytest_args)
    if plan.full_fallback_reason is None:
        cmd.extend(plan.test_files)
    return cmd, mode


def format_rationale(plan: SelectionPlan, mode: str | None = None) -> str:
    """Format the required 1-line rationale stating exact diff scope and selection."""
    prefix = f"[test-changed] scope={plan.scope_label} changed={plan.changed_count}"
    if plan.skip_reason is not None:
        return f"{prefix} ({plan.skip_reason}) -> 0 tests (skipping pytest)"
    if plan.full_fallback_reason is not None:
        return (
            f"{prefix} -> full suite ({mode or '-n auto'}; {plan.full_fallback_reason})"
        )
    count = len(plan.test_files)
    preview_items = list(plan.test_files[:3])
    if count > 3:
        preview = f"{', '.join(preview_items)}, ... (+{count - 3} more)"
    else:
        preview = ", ".join(preview_items)
    return f"{prefix} -> {count} test file(s) ({mode or 'sequential'}): {preview}"


def parse_cli_args(argv: list[str]) -> tuple[str | None, bool, bool, list[str]]:
    """Parse ``[base] [--all] [--dry-run] [-- <pytest args...>]``."""
    base: str | None = None
    force_all = False
    dry_run = False
    extra: list[str] = []

    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--":
            extra.extend(argv[i + 1 :])
            break
        if arg == "--all":
            force_all = True
        elif arg == "--dry-run":
            dry_run = True
        elif arg in {"-h", "--help"}:
            print(
                "Usage: test_changed.py [base] [--all] [--dry-run] [-- <pytest args>]"
            )
            sys.exit(0)
        elif arg.startswith("-"):
            extra.extend(argv[i:])
            break
        elif base is None:
            base = arg
        else:
            extra.extend(argv[i:])
            break
        i += 1
    return base, force_all, dry_run, extra


def main(argv: list[str] | None = None, *, root: Path = ROOT) -> int:
    """CLI entrypoint for ``just test-changed``."""
    base, force_all, dry_run, extra_pytest_args = parse_cli_args(
        sys.argv[1:] if argv is None else argv
    )
    try:
        scope = resolve_diff_scope(base, root=root)
    except ValueError as err:
        print(f"[test-changed] ERROR: {err}", file=sys.stderr)
        return 2

    plan = plan_selection(scope, force_all=force_all, root=root)
    if plan.skip_reason is not None:
        print(format_rationale(plan), flush=True)
        return 0

    cmd, mode = build_pytest_command(plan, extra_pytest_args)
    print(format_rationale(plan, mode=mode), flush=True)
    if dry_run:
        return 0

    proc = subprocess.run(cmd, cwd=root, check=False)  # noqa: S603 - local pytest
    if (
        proc.returncode == PYTEST_NO_TESTS_COLLECTED
        and plan.full_fallback_reason is None
        and not _has_user_filter_flag(extra_pytest_args)
    ):
        print(
            "[test-changed] pytest collected 0 matching tests (exit 5 -> 0)",
            flush=True,
        )
        return 0
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
