"""Contract tests for the race-free ``pre-push`` lefthook layout & test script."""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
LEFTHOOK_YML = ROOT / "lefthook.yml"
PREPUSH_SCRIPT = ROOT / "scripts" / "pre-push-tests.sh"
ZERO_OID = "0" * 40


def _clean_git_env() -> dict[str, str]:
    """Return a copy of the environment without repo-binding GIT_* variables."""
    return {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("GIT_") or k == "GIT_EXEC_PATH"
    }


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
    stdin_text: str = "",
) -> subprocess.CompletedProcess[str]:
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is required to exercise scripts/pre-push-tests.sh")
    env = _clean_git_env()
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
    env.pop("PLBP_PREPUSH_TESTS", None)
    if extra_env:
        env.update(extra_env)
    return subprocess.run(  # noqa: S603
        [bash, str(PREPUSH_SCRIPT)],
        cwd=repo,
        env=env,
        input=stdin_text,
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

    # Every `uv run` invocation (including compound `&&` commands) MUST pass `--no-sync`.
    for name, job in subjobs.items():
        cmd = job["run"]
        assert not re.search(r"\buv\s+run\b(?!\s+--no-sync\b)", cmd), (
            f"pre-push job {name!r} has a `uv run` without `--no-sync`: {cmd!r}"
        )

    assert "scripts/pre-push-tests.sh" in subjobs["test"]["run"]
    assert subjobs["test"].get("use_stdin") is True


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


def test_pre_push_script_skips_strict_docs_only_push_and_deletions(tmp_path):
    repo = _init_git_repo_with_origin(tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log_file = tmp_path / "uv.log"
    _make_fake_uv(bin_dir, log_file)

    _git(repo, "checkout", "-q", "-b", "docs/update")
    (repo / "docs" / "guide.md").write_text("# Updated guide\n", encoding="utf-8")
    _git(repo, "add", "docs/guide.md")
    _git(repo, "commit", "-q", "-m", "docs: update guide")
    docs_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()

    stdin_docs = (
        f"refs/heads/docs/update {docs_sha} refs/heads/docs/update {ZERO_OID}\n"
    )
    res = _run_prepush(repo, bin_dir, stdin_text=stdin_docs)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "SKIP: docs-only push" in res.stdout
    assert not log_file.exists()

    # Deletion-only push has no commits to test and skips cleanly.
    stdin_del = f"(delete) {ZERO_OID} refs/heads/old-branch {docs_sha}\n"
    res_del = _run_prepush(repo, bin_dir, stdin_text=stdin_del)
    assert res_del.returncode == 0, res_del.stdout + res_del.stderr
    assert "SKIP: ref deletion only" in res_del.stdout
    assert not log_file.exists()


def test_pre_push_script_inspects_pushed_refs_not_head_and_fails_closed(tmp_path):
    repo = _init_git_repo_with_origin(tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log_file = tmp_path / "uv.log"
    _make_fake_uv(bin_dir, log_file)

    # Create a code branch and a docs-only branch; keep HEAD on the docs branch.
    _git(repo, "checkout", "-q", "-b", "feat/code")
    (repo / "src" / "app.py").write_text("x = 2\n", encoding="utf-8")
    _git(repo, "add", "src/app.py")
    _git(repo, "commit", "-q", "-m", "feat: update app")
    code_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()

    _git(repo, "checkout", "-q", "main")
    _git(repo, "checkout", "-q", "-b", "docs/only")
    (repo / "docs" / "guide.md").write_text("# Docs only\n", encoding="utf-8")
    _git(repo, "add", "docs/guide.md")
    _git(repo, "commit", "-q", "-m", "docs: edit guide")
    docs_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()

    # Cross-branch push (`git push origin feat/code` while HEAD is on docs/only)
    # MUST run the full non-live suite instead of inspecting HEAD.
    stdin_cross = f"refs/heads/feat/code {code_sha} refs/heads/feat/code {ZERO_OID}\n"
    res_cross = _run_prepush(repo, bin_dir, stdin_text=stdin_cross)
    assert res_cross.returncode == 0, res_cross.stdout + res_cross.stderr
    assert log_file.exists()
    args = log_file.read_text(encoding="utf-8").strip()
    assert "run --no-sync pytest -m not live -n auto -q --tb=short --no-header" in args

    # Multi-ref push mixing a docs ref and a code ref MUST run the full suite.
    log_file.unlink()
    stdin_multi = (
        f"refs/heads/docs/only {docs_sha} refs/heads/docs/only {ZERO_OID}\n"
        f"refs/heads/feat/code {code_sha} refs/heads/feat/code {ZERO_OID}\n"
    )
    res_multi = _run_prepush(repo, bin_dir, stdin_text=stdin_multi)
    assert res_multi.returncode == 0, res_multi.stdout + res_multi.stderr
    assert log_file.exists()

    # Missing stdin (e.g. `lefthook run pre-push --force`) fails closed.
    log_file.unlink()
    res_empty = _run_prepush(repo, bin_dir, stdin_text="")
    assert res_empty.returncode == 0
    assert log_file.exists()

    # No-op push (local_oid == remote_oid) also fails closed.
    log_file.unlink()
    main_sha = _git(repo, "rev-parse", "main").stdout.strip()
    stdin_noop = f"refs/heads/main {main_sha} refs/heads/main {main_sha}\n"
    res_noop = _run_prepush(repo, bin_dir, stdin_text=stdin_noop)
    assert res_noop.returncode == 0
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
