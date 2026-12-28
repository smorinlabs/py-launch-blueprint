"""Contract tests for the race-free ``pre-push`` lefthook layout & test script."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
LEFTHOOK_YML = ROOT / "lefthook.yml"
PREPUSH_SCRIPT = ROOT / "scripts" / "pre-push-tests.sh"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    git = shutil.which("git")
    assert git is not None
    return subprocess.run(  # noqa: S603
        [git, *args],
        cwd=repo,
        text=True,
        capture_output=True,
        check=True,
    )


def _make_fake_uv(bin_dir: Path, log_file: Path) -> None:
    uv_shim = bin_dir / "uv"
    uv_shim.write_text(
        f'#!/usr/bin/env bash\nprintf "%s\\n" "$*" > "{log_file}"\nexit 0\n',
        encoding="utf-8",
    )
    uv_shim.chmod(uv_shim.stat().st_mode | stat.S_IXUSR)


def _init_git_repo_with_origin(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "src").mkdir(parents=True)
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    (repo / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    (repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")

    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: init")
    sha = _git(repo, "rev-parse", "HEAD").stdout.strip()
    _git(repo, "update-ref", "refs/remotes/origin/main", sha)
    _git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    return repo


def _run_prepush(
    repo: Path,
    bin_dir: Path,
    *,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is required to exercise scripts/pre-push-tests.sh")
    env = os.environ.copy()
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
    env.pop("PLBP_PREPUSH_TESTS", None)
    if extra_env:
        env.update(extra_env)
    return subprocess.run(  # noqa: S603
        [bash, str(PREPUSH_SCRIPT)],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def test_lefthook_pre_push_syncs_once_then_runs_no_sync_jobs_in_parallel():
    config = yaml.safe_load(LEFTHOOK_YML.read_text(encoding="utf-8"))
    pre_push = config["pre-push"]

    assert pre_push.get("piped") is True
    assert "commands" not in pre_push, (
        "use piped jobs + parallel group to avoid .venv race"
    )
    jobs = pre_push["jobs"]
    assert len(jobs) == 2

    sync_job = jobs[0]
    assert sync_job["name"] == "sync-env"
    assert "uv sync --locked --group dev --extra cli --extra web" in sync_job["run"]

    checks_group = jobs[1]["group"]
    assert checks_group.get("parallel") is True
    subjobs = {job["name"]: job for job in checks_group["jobs"]}
    assert {
        "gitleaks-range",
        "bandit",
        "ty",
        "import-boundaries",
        "module-boundaries",
        "openapi-snapshot",
        "press-verify",
        "test",
    } <= set(subjobs)

    # Every `uv run` inside the parallel group MUST pass `--no-sync`.
    for name, job in subjobs.items():
        cmd = job["run"]
        if "uv run" in cmd:
            assert "uv run --no-sync" in cmd, f"pre-push job {name!r} missing --no-sync"

    assert "scripts/pre-push-tests.sh" in subjobs["test"]["run"]


def test_pre_push_script_escape_hatch_skips_pytest(tmp_path):
    repo = _init_git_repo_with_origin(tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log_file = tmp_path / "uv.log"
    _make_fake_uv(bin_dir, log_file)

    res = _run_prepush(repo, bin_dir, extra_env={"PLBP_PREPUSH_TESTS": "0"})
    assert res.returncode == 0
    assert "PLBP_PREPUSH_TESTS=0" in res.stdout
    assert not log_file.exists()


def test_pre_push_script_skips_strict_docs_only_commits(tmp_path):
    repo = _init_git_repo_with_origin(tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log_file = tmp_path / "uv.log"
    _make_fake_uv(bin_dir, log_file)

    _git(repo, "checkout", "-q", "-b", "docs/update")
    (repo / "docs" / "guide.md").write_text("# Updated guide\n", encoding="utf-8")
    _git(repo, "add", "docs/guide.md")
    _git(repo, "commit", "-q", "-m", "docs: update guide")

    res = _run_prepush(repo, bin_dir)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "SKIP: docs-only diff" in res.stdout
    assert not log_file.exists()


def test_pre_push_script_runs_full_non_live_suite_on_code_and_fails_closed(tmp_path):
    repo = _init_git_repo_with_origin(tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log_file = tmp_path / "uv.log"
    _make_fake_uv(bin_dir, log_file)

    # Code commit triggers full non-live suite with --no-sync and -n auto.
    _git(repo, "checkout", "-q", "-b", "feat/code")
    (repo / "src" / "app.py").write_text("x = 2\n", encoding="utf-8")
    _git(repo, "add", "src/app.py")
    _git(repo, "commit", "-q", "-m", "feat: update app")

    res = _run_prepush(repo, bin_dir)
    assert res.returncode == 0, res.stdout + res.stderr
    assert log_file.exists()
    args = log_file.read_text(encoding="utf-8").strip()
    assert "run --no-sync pytest -m not live -n auto -q --tb=short --no-header" in args

    # Empty diff on default branch also fails closed and runs full suite.
    log_file.unlink()
    _git(repo, "checkout", "-q", "main")
    res_empty = _run_prepush(repo, bin_dir)
    assert res_empty.returncode == 0
    assert log_file.exists()


def test_pre_push_script_scrubs_git_local_env_vars_before_pytest(tmp_path):
    repo = _init_git_repo_with_origin(tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    env_dump = tmp_path / "uv_env.txt"
    uv_shim = bin_dir / "uv"
    uv_shim.write_text(
        f'#!/usr/bin/env bash\nenv | grep "^GIT_" > "{env_dump}" || true\nexit 0\n',
        encoding="utf-8",
    )
    uv_shim.chmod(uv_shim.stat().st_mode | stat.S_IXUSR)

    res = _run_prepush(
        repo,
        bin_dir,
        extra_env={
            "GIT_DIR": str(repo / ".git"),
            "GIT_WORK_TREE": str(repo),
            "GIT_INDEX_FILE": str(repo / ".git" / "index"),
            "GIT_PREFIX": "",
        },
    )
    assert res.returncode == 0, res.stdout + res.stderr
    leaked = env_dump.read_text(encoding="utf-8").strip()
    assert "GIT_DIR=" not in leaked
    assert "GIT_WORK_TREE=" not in leaked
    assert "GIT_INDEX_FILE=" not in leaked
    assert "GIT_PREFIX=" not in leaked
