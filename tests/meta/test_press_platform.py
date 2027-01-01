"""Setup must work where template-press has no wheel, and say what is missing.

template-press ships compiled wheels for macOS, Linux (x86_64 and ARM64) and
Windows x64 only, so Windows on ARM64 cannot install it.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
# `platform.machine()` values: Windows reports ARM64, Linux aarch64, macOS arm64.
UNSUPPORTED = ("ARM64",)
SUPPORTED = ("aarch64", "arm64", "x86_64")


def _shim(bin_dir: Path, name: str, body: str) -> None:
    path = bin_dir / name
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


def _run(tmp_path: Path, machine: str, *command: str, press: bool = False):
    if sys.platform == "win32":
        pytest.skip("POSIX shims stand in for uname and uv")
    executable = shutil.which(command[0])
    if executable is None:
        pytest.skip(f"{command[0]} is not installed")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    # Emulated shells report another machine than Python, whose value the
    # dependency marker uses; `uname` must not decide.
    _shim(bin_dir, "uname", '[ "$1" = -m ] && echo x86_64 || echo Linux')
    _shim(
        bin_dir,
        "uv",
        f'case "$*" in *platform.machine*) echo {machine};; *) echo "uv $*";; esac',
    )
    if press:
        _shim(bin_dir, "press", "exit 0")
    # Exclude the dev environment: it holds a real `press` on supported hosts.
    for tool in ("bash", "sh", "git"):
        found = shutil.which(tool)
        assert found is not None
        (bin_dir / tool).symlink_to(found)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}/usr/bin{os.pathsep}/bin"}
    return subprocess.run(  # noqa: S603 — fixed repository commands
        [executable, *command[1:]],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _hook_command() -> str:
    config = yaml.safe_load((ROOT / "lefthook.yml").read_text(encoding="utf-8"))
    jobs = config["pre-push"]["jobs"][1]["group"]["jobs"]
    return next(job["run"] for job in jobs if job["name"] == "press-verify")


def test_lock_omits_press_only_where_it_has_no_wheel() -> None:
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    markers = [
        dependency.get("marker", "")
        for package in lock["package"]
        for dependency in package.get("dev-dependencies", {}).get("dev", [])
        if dependency["name"] == "template-press"
    ]
    assert len(markers) == 1
    assert set(markers[0].split(" and ")) == {
        f"platform_machine != '{machine}'" for machine in UNSUPPORTED
    }


@pytest.mark.parametrize("machine", UNSUPPORTED)
def test_hook_skips_loudly_without_a_wheel(tmp_path, machine) -> None:
    result = _run(tmp_path, machine, "sh", "-c", _hook_command())
    assert result.returncode == 0, result.stderr
    assert "SKIP" in result.stderr and "Windows ARM64" in result.stderr
    assert "uv run" not in result.stdout


@pytest.mark.parametrize("machine", UNSUPPORTED)
def test_recipe_fails_clearly_without_a_wheel(tmp_path, machine) -> None:
    result = _run(tmp_path, machine, "just", "press-verify")
    assert result.returncode != 0
    assert "FAIL" in result.stderr and "Windows ARM64" in result.stderr
    assert "uv run" not in result.stdout


def test_local_ci_continues_past_press_without_a_wheel(tmp_path) -> None:
    justfile = (ROOT / "Justfile").read_text(encoding="utf-8")
    assert 'run_step "press-verify" just press-verify skip\n' in justfile
    result = _run(tmp_path, "ARM64", "just", "press-verify", "skip")
    assert result.returncode == 0, result.stderr
    assert "SKIP" in result.stderr
    assert "uv run" not in result.stdout


@pytest.mark.parametrize("machine", SUPPORTED)
def test_supported_platforms_always_run_press(tmp_path, machine) -> None:
    # A missing `press` here is a broken environment, never a reason to skip.
    result = _run(tmp_path, machine, "sh", "-c", _hook_command())
    assert result.stdout.strip() == "uv run --no-sync press verify"


@pytest.mark.parametrize("machine", SUPPORTED)
def test_recipe_runs_press_even_when_told_to_skip(tmp_path, machine) -> None:
    result = _run(tmp_path, machine, "just", "press-verify", "skip")
    assert result.stdout.strip() == "uv run --locked press verify", result.stderr


@pytest.mark.parametrize("wheel", ["manylinux_2_17_aarch64", "musllinux_1_2_aarch64"])
def test_lock_has_linux_arm64_wheels(wheel) -> None:
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    press = next(p for p in lock["package"] if p["name"] == "template-press")
    assert any(wheel in file["url"] for file in press["wheels"])


def test_source_built_press_is_used_on_windows_arm64(tmp_path) -> None:
    result = _run(tmp_path, "ARM64", "just", "press-verify", press=True)
    assert result.stdout.strip() == "uv run --locked press verify", result.stderr
