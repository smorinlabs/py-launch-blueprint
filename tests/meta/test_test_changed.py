"""Contract tests for ``scripts/test_changed.py`` (inner-loop selective TIA)."""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "test_changed.py"


@pytest.fixture(autouse=True)
def _scrub_git_env(monkeypatch):
    """Prevent inherited git-hook GIT_* env vars from binding temp repos."""
    for key in list(os.environ):
        if key.startswith("GIT_") and key != "GIT_EXEC_PATH":
            monkeypatch.delenv(key, raising=False)


def _clean_git_env() -> dict[str, str]:
    return {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("GIT_") or k == "GIT_EXEC_PATH"
    }


def _load_module():
    name = "test_changed_under_test"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    git = shutil.which("git")
    assert git is not None
    return subprocess.run(  # noqa: S603
        [git, "-c", "commit.gpgsign=false", *args],
        cwd=repo,
        env=_clean_git_env(),
        text=True,
        capture_output=True,
        check=True,
    )


def _init_sample_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "sample"
    pkg = repo / "src" / "demo_pkg"
    (pkg / "core").mkdir(parents=True)
    (repo / "tests" / "core").mkdir(parents=True)
    (repo / "tests" / "meta").mkdir(parents=True)
    (repo / "docs").mkdir(parents=True)

    (repo / "pyproject.toml").write_text(
        '[project]\nname = "demo_pkg"\nversion = "0.1.0"\n'
        '[tool.uv.build-backend]\nmodule-name = "demo_pkg"\nmodule-root = "src"\n',
        encoding="utf-8",
    )
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    (repo / "Justfile").write_text("default:\n    @echo hi\n", encoding="utf-8")
    (repo / "tach.toml").write_text('source_roots = ["src"]\n', encoding="utf-8")
    (repo / "lefthook.yml").write_text("min_version: 1.13.0\n", encoding="utf-8")

    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core" / "alpha.py").write_text(
        "def alpha() -> int:\n    return 1\n", encoding="utf-8"
    )
    (pkg / "core" / "beta.py").write_text(
        "def beta() -> int:\n    return 2\n", encoding="utf-8"
    )
    (repo / "tests" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "tests" / "conftest.py").write_text("", encoding="utf-8")
    (repo / "tests" / "core" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "tests" / "core" / "test_alpha.py").write_text(
        "from demo_pkg.core.alpha import alpha\n\n"
        "def test_alpha():\n    assert alpha() == 1\n",
        encoding="utf-8",
    )
    (repo / "tests" / "core" / "test_beta.py").write_text(
        "from demo_pkg.core.beta import beta\n\n"
        "def test_beta():\n    assert beta() == 2\n",
        encoding="utf-8",
    )
    (repo / "tests" / "meta" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "tests" / "meta" / "test_justfile.py").write_text(
        "def test_just():\n    assert True\n", encoding="utf-8"
    )
    (repo / "tests" / "meta" / "test_check_gate.py").write_text(
        "def test_gate():\n    assert True\n", encoding="utf-8"
    )
    (repo / "tests" / "meta" / "test_library_boundaries.py").write_text(
        "def test_bounds():\n    assert True\n", encoding="utf-8"
    )
    (repo / "tests" / "meta" / "test_pre_push_hook.py").write_text(
        "def test_prepush():\n    assert True\n", encoding="utf-8"
    )

    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: initial")
    # Set up origin/main + origin/HEAD pointing at initial main commit.
    head_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()
    _git(repo, "update-ref", "refs/remotes/origin/main", head_sha)
    _git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    return repo


def test_working_tree_staged_unstaged_and_untracked(tmp_path):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    # Staged edit to alpha.py + brand-new untracked test file.
    alpha = repo / "src" / "demo_pkg" / "core" / "alpha.py"
    alpha.write_text("def alpha() -> int:\n    return 10\n", encoding="utf-8")
    _git(repo, "add", "src/demo_pkg/core/alpha.py")

    untracked = repo / "tests" / "core" / "test_brand_new.py"
    untracked.write_text("def test_new():\n    assert True\n", encoding="utf-8")

    scope = mod.resolve_diff_scope(root=repo)
    assert scope.label == "working-tree+untracked (vs HEAD)"
    assert set(scope.changed_files) == {
        "src/demo_pkg/core/alpha.py",
        "tests/core/test_brand_new.py",
    }

    plan = mod.plan_selection(scope, root=repo)
    assert plan.full_fallback_reason is None
    assert plan.skip_reason is None
    assert set(plan.test_files) == {
        "tests/core/test_alpha.py",
        "tests/core/test_brand_new.py",
        "tests/meta/test_library_boundaries.py",
    }
    assert "tests/core/test_beta.py" not in plan.test_files


def test_clean_tree_falls_back_to_merge_base_and_handles_detached_head(tmp_path):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    # Clean tree on main (0 commits ahead) -> skips pytest with exit 0.
    scope_zero = mod.resolve_diff_scope(root=repo)
    plan_zero = mod.plan_selection(scope_zero, root=repo)
    assert plan_zero.skip_reason == "no changed files"

    # Commit a change on a feature branch, then detach HEAD.
    _git(repo, "checkout", "-q", "-b", "feat/beta")
    beta = repo / "src" / "demo_pkg" / "core" / "beta.py"
    beta.write_text("def beta() -> int:\n    return 20\n", encoding="utf-8")
    _git(repo, "add", "src/demo_pkg/core/beta.py")
    _git(repo, "commit", "-q", "-m", "feat: update beta")
    _git(repo, "checkout", "-q", "--detach", "HEAD")

    scope = mod.resolve_diff_scope(root=repo)
    assert "clean-tree (origin/main" in scope.label
    assert scope.changed_files == ("src/demo_pkg/core/beta.py",)

    plan = mod.plan_selection(scope, root=repo)
    assert set(plan.test_files) == {
        "tests/core/test_beta.py",
        "tests/meta/test_library_boundaries.py",
    }


def test_explicit_base_combines_committed_and_working_tree_and_rejects_invalid(
    tmp_path,
):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    _git(repo, "checkout", "-q", "-b", "feat/combo")
    (repo / "src" / "demo_pkg" / "core" / "alpha.py").write_text(
        "def alpha() -> int:\n    return 11\n", encoding="utf-8"
    )
    _git(repo, "add", "src/demo_pkg/core/alpha.py")
    _git(repo, "commit", "-q", "-m", "feat: alpha")

    # Dirty unstaged change to beta.py on top of the committed branch change.
    (repo / "src" / "demo_pkg" / "core" / "beta.py").write_text(
        "def beta() -> int:\n    return 22\n", encoding="utf-8"
    )

    scope = mod.resolve_diff_scope("origin/main", root=repo)
    assert "base=origin/main" in scope.label
    assert set(scope.changed_files) == {
        "src/demo_pkg/core/alpha.py",
        "src/demo_pkg/core/beta.py",
    }

    with pytest.raises(ValueError, match="base ref not found"):
        mod.resolve_diff_scope("refs/heads/does-not-exist", root=repo)


def test_missing_default_base_and_unrelated_history_fail_closed(tmp_path):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    # Create an unrelated orphan branch with no common ancestor to main.
    _git(repo, "checkout", "-q", "--orphan", "orphan")
    _git(repo, "commit", "-q", "-m", "chore: orphan root")

    scope = mod.resolve_diff_scope(root=repo)
    assert scope.full_fallback_reason is not None
    assert "no merge-base" in scope.full_fallback_reason

    # Delete all default base refs (origin/HEAD, origin/main, main) -> fail closed.
    _git(repo, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    _git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    _git(repo, "branch", "-D", "main")
    scope_no_base = mod.resolve_diff_scope(root=repo)
    assert scope_no_base.full_fallback_reason is not None
    assert "no base ref found" in scope_no_base.full_fallback_reason


def test_deleted_source_triggers_importers_and_deleted_test_is_filtered(tmp_path):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    # Deleting alpha.py must still select test_alpha.py (which imports it).
    (repo / "src" / "demo_pkg" / "core" / "alpha.py").unlink()
    # Deleting test_beta.py must not pass a nonexistent path to pytest.
    (repo / "tests" / "core" / "test_beta.py").unlink()

    scope = mod.resolve_diff_scope(root=repo)
    plan = mod.plan_selection(scope, root=repo)
    assert "tests/core/test_alpha.py" in plan.test_files
    assert "tests/core/test_beta.py" not in plan.test_files


def test_docs_only_exits_zero_and_skips_pytest(tmp_path, capsys):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    (repo / "README.md").write_text("# Demo updated\n", encoding="utf-8")
    (repo / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")

    rc = mod.main([], root=repo)
    captured = capsys.readouterr()
    assert rc == 0
    assert "docs-only diff" in captured.out
    assert "skipping pytest" in captured.out


def test_global_config_fallback_for_pyproject_and_conftest(tmp_path):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    scope_pyp = mod.DiffScope("working-tree+untracked (vs HEAD)", ("pyproject.toml",))
    plan_pyp = mod.plan_selection(scope_pyp, root=repo)
    assert plan_pyp.full_fallback_reason == "global config changed: pyproject.toml"
    cmd, mode = mod.build_pytest_command(plan_pyp, [])
    assert mode == "-n auto"
    assert "-n" in cmd and "auto" in cmd

    scope_cf = mod.DiffScope("working-tree+untracked (vs HEAD)", ("tests/conftest.py",))
    plan_cf = mod.plan_selection(scope_cf, root=repo)
    assert plan_cf.full_fallback_reason == "global config changed: tests/conftest.py"


def test_meta_file_routing_and_fork_safe_missing_targets(tmp_path):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    # Justfile routes to test_justfile, test_check_gate, test_pre_push_hook.
    plan_jf = mod.plan_selection(
        mod.DiffScope("wt", ("Justfile",)),
        root=repo,
    )
    assert set(plan_jf.test_files) == {
        "tests/meta/test_justfile.py",
        "tests/meta/test_check_gate.py",
        "tests/meta/test_pre_push_hook.py",
    }

    # tach.toml routes to test_library_boundaries.
    plan_tach = mod.plan_selection(
        mod.DiffScope("wt", ("tach.toml",)),
        root=repo,
    )
    assert plan_tach.test_files == ("tests/meta/test_library_boundaries.py",)

    # lefthook.yml routes to test_pre_push_hook + test_check_gate.
    plan_lh = mod.plan_selection(
        mod.DiffScope("wt", ("lefthook.yml",)),
        root=repo,
    )
    assert set(plan_lh.test_files) == {
        "tests/meta/test_pre_push_hook.py",
        "tests/meta/test_check_gate.py",
    }

    # Blueprint-only removed meta tests (e.g. .contributors.yml in a pressed fork)
    # are cleanly filtered when absent from disk without raising or failing.
    plan_removed = mod.plan_selection(
        mod.DiffScope("wt", (".contributors.yml",)),
        root=repo,
    )
    assert plan_removed.skip_reason == "no impacted test files"


def test_adaptive_parallelism_and_exit_code_5_translation(
    tmp_path, monkeypatch, capsys
):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    small_plan = mod.SelectionPlan("wt", 1, ("tests/core/test_alpha.py",))
    cmd_small, mode_small = mod.build_pytest_command(small_plan, [])
    assert mode_small == "sequential"
    assert "-n" not in cmd_small
    assert (
        "-q" in cmd_small and "--tb=short" in cmd_small and "--no-header" in cmd_small
    )

    large_files = tuple(f"tests/core/test_{i}.py" for i in range(10))
    large_plan = mod.SelectionPlan("wt", 1, large_files)
    cmd_large, mode_large = mod.build_pytest_command(large_plan, [])
    assert mode_large == "-n auto"
    assert "-n" in cmd_large and "auto" in cmd_large

    # Pytest exit code 5 (NO_TESTS_COLLECTED) translates cleanly to 0 on selective runs.
    (repo / "src" / "demo_pkg" / "core" / "alpha.py").write_text(
        "def alpha() -> int:\n    return 99\n", encoding="utf-8"
    )

    real_run = mod.subprocess.run

    def _fake_run(cmd, *args, **kwargs):
        if "-m" in cmd and "pytest" in cmd:
            return subprocess.CompletedProcess(cmd, returncode=5)
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(mod.subprocess, "run", _fake_run)
    rc = mod.main([], root=repo)
    out = capsys.readouterr().out
    assert rc == 0
    assert "exit 5 -> 0" in out

    # Explicit user filter flags (-k / -m) must preserve pytest exit code 5.
    for extra in (
        ["-k", "typo"],
        ["-ktypo"],
        ["--keyword=typo"],
        ["-m", "slow"],
        ["--markexpr", "slow"],
    ):
        rc_filtered = mod.main(["--", *extra], root=repo)
        assert rc_filtered == 5, f"expected exit 5 preserved for {extra!r}"


def test_unimported_new_package_module_selects_library_boundaries(tmp_path):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    # Brand-new unimported module under src/demo_pkg/core/ has no import edges
    # to any test, yet test_library_boundaries.py scans package files via rglob().
    unimported = repo / "src" / "demo_pkg" / "core" / "unimported.py"
    unimported.write_text("import requests\n", encoding="utf-8")

    scope = mod.resolve_diff_scope(root=repo)
    plan = mod.plan_selection(scope, root=repo)
    assert plan.full_fallback_reason is None
    assert plan.skip_reason is None
    assert plan.test_files == ("tests/meta/test_library_boundaries.py",)


def test_git_query_failure_fails_closed_to_full_suite(tmp_path, monkeypatch):
    mod = _load_module()
    repo = _init_sample_repo(tmp_path)

    real_git = mod._git

    def _failing_diff(*args, cwd=mod.ROOT):
        if args and args[0] == "diff":
            return subprocess.CompletedProcess(
                ["git", *args],
                returncode=128,
                stdout="",
                stderr="fatal: bad object HEAD",
            )
        return real_git(*args, cwd=cwd)

    monkeypatch.setattr(mod, "_git", _failing_diff)
    scope = mod.resolve_diff_scope(root=repo)
    assert scope.full_fallback_reason is not None
    assert "git diff failed" in scope.full_fallback_reason
    plan = mod.plan_selection(scope, root=repo)
    assert plan.full_fallback_reason is not None
