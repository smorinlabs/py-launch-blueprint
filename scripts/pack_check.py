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

"""Build, inspect, and smoke-test wheels and sdists in isolated venvs (ADR 0020).

Verifies:
1. ``uv build`` produces a wheel and sdist that pass ``twine check``.
2. Wheel contents contain ``py.typed`` and never leak ``ruff.toml``,
   ``.ruff_cache``, ``tests/``, or ``docs/``.
3. Wheel ``METADATA`` declares ONLY ``pydantic`` as an unconditional runtime
   dependency, with every adapter/capability gated behind optional extras.
4. Installing the wheel and sdist into fresh ``--no-dev`` venvs (base only)
   works end-to-end as a standalone library with zero CLI/web/HTTP/logging
   packages installed, and raises actionable missing-extra errors when optional
   adapters are invoked without their extras.
5. Unless ``--base-only`` is passed, installing ``[cli]`` and ``[web]`` extras
   from the built wheel smoke-tests the CLI entrypoint and FastAPI app factory.
"""

from __future__ import annotations

import argparse
import email
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_WHEEL_SEGMENTS = ("ruff.toml", ".ruff_cache", "__pycache__")
FORBIDDEN_WHEEL_PREFIXES = ("tests/", "docs/", "scripts/")


def _run(
    cmd: list[str], *, cwd: Path = ROOT, check: bool = True
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(  # noqa: S603 - explicit trusted packaging commands
        cmd,
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise RuntimeError(
            f"command failed ({result.returncode}): {' '.join(cmd)}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def _project_info(root: Path) -> tuple[str, str, dict[str, str], set[str]]:
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    project = pyproject["project"]
    dist_name: str = project["name"]
    module_name: str = pyproject["tool"]["uv"]["build-backend"]["module-name"]
    scripts: dict[str, str] = dict(project.get("scripts", {}))
    extras = set(project.get("optional-dependencies", {}).keys())
    return dist_name, module_name, scripts, extras


def _parse_req_name(spec: str) -> str:
    head = spec.split(";", 1)[0].strip()
    match = re.match(r"^([A-Za-z0-9._-]+)", head)
    if not match:
        raise AssertionError(f"could not parse requirement name from {spec!r}")
    return match.group(1).lower().replace("_", "-")


def _require(condition: object, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def _inspect_wheel(wheel: Path, module_name: str, expected_extras: set[str]) -> None:
    with zipfile.ZipFile(wheel) as zf:
        names = zf.namelist()
        py_typed = f"{module_name}/py.typed"
        _require(py_typed in names, f"missing {py_typed} in wheel {wheel.name}")

        for name in names:
            for prefix in FORBIDDEN_WHEEL_PREFIXES:
                _require(
                    not name.startswith(prefix),
                    f"forbidden top-level path {name!r} leaked into wheel",
                )
            for forbidden in FORBIDDEN_WHEEL_SEGMENTS:
                _require(
                    forbidden not in name.split("/"),
                    f"forbidden entry {name!r} leaked into wheel",
                )

        meta_files = [n for n in names if n.endswith(".dist-info/METADATA")]
        _require(len(meta_files) == 1, f"expected 1 METADATA file, found {meta_files}")
        msg = email.message_from_bytes(zf.read(meta_files[0]))
        reqs = msg.get_all("Requires-Dist") or []
        base_reqs = {_parse_req_name(r) for r in reqs if "; extra ==" not in r}
        _require(
            base_reqs == {"pydantic"},
            f"base wheel dependencies must be strictly {{'pydantic'}}, got {base_reqs}",
        )
        provides_extras = set(msg.get_all("Provides-Extra") or [])
        _require(
            provides_extras == expected_extras,
            f"wheel Provides-Extra mismatch: {provides_extras} != {expected_extras}",
        )


def _inspect_sdist(sdist: Path, module_name: str) -> None:
    with tarfile.open(sdist, "r:gz") as tf:
        names = tf.getnames()
        _require(
            any(n.endswith(f"/{module_name}/py.typed") for n in names),
            f"missing {module_name}/py.typed in sdist {sdist.name}",
        )
        for name in names:
            parts = name.split("/")
            _require("ruff.toml" not in parts, f"ruff.toml leaked into sdist: {name}")
            _require(
                ".ruff_cache" not in parts, f".ruff_cache leaked into sdist: {name}"
            )


def _venv_python(venv_dir: Path) -> Path:
    if sys.platform == "win32":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _venv_bin(venv_dir: Path, name: str) -> Path:
    if sys.platform == "win32":
        return venv_dir / "Scripts" / f"{name}.exe"
    return venv_dir / "bin" / name


def _smoke_base_install(
    artifact: Path,
    *,
    module_name: str,
    has_cli: bool,
    has_web: bool,
    cli_bin_name: str | None,
    scratch: Path,
) -> None:
    venv_dir = scratch / f"venv-base-{artifact.suffix.lstrip('.')}"
    _run(["uv", "venv", "--python", sys.executable, str(venv_dir)])
    py = _venv_python(venv_dir)
    _run(["uv", "pip", "install", "--python", str(py), str(artifact)])

    script = f"""
import importlib
import importlib.metadata as md
import tempfile
from pathlib import Path
import {module_name} as lib

installed = {{d.metadata["Name"].lower().replace("_", "-") for d in md.distributions()}}
forbidden = {{
    "click",
    "rich",
    "requests",
    "tomli-w",
    "structlog",
    "fastapi",
    "uvicorn",
    "starlette",
}}
leaked = sorted(installed & forbidden)
assert not leaked, f"base install pulled forbidden packages: {{leaked}}"

core = lib.create_core(
    source="memory",
    projects=[lib.Project(id="1", name="Alpha", workspace="Acme")],
    workspaces={{"Acme": "ws-1"}},
)
assert [p.id for p in core.projects.list_projects(workspace="Acme")] == ["1"]
assert core.projects.get_project("1").name == "Alpha"

with tempfile.TemporaryDirectory() as tmp:
    cfg = lib.load_config(config_file=str(Path(tmp) / "missing.toml"))
    report = lib.run_diagnostics(cfg)
    assert report.checks
    bundle = lib.build_bundle(cfg, report)
    assert bundle.version == lib.__version__

    try:
        lib.set_config_value(Path(tmp) / "cfg.toml", "logging.level", "info")
    except ModuleNotFoundError as exc:
        assert "config" in str(exc), f"unexpected config error: {{exc}}"
    else:
        raise AssertionError("set_config_value succeeded without [config] extra")

try:
    lib.build_projects_service("fake-token")
except ModuleNotFoundError as exc:
    assert "http" in str(exc), f"unexpected http error: {{exc}}"
else:
    raise AssertionError("build_projects_service succeeded without [http] extra")

try:
    importlib.import_module("{module_name}.logging")
except ModuleNotFoundError as exc:
    assert "logging" in str(exc), f"unexpected logging error: {{exc}}"
else:
    raise AssertionError("logging module imported without [logging] extra")

if {has_cli!r}:
    try:
        getattr(importlib.import_module("{module_name}.cli"), "cli")
    except ModuleNotFoundError as exc:
        assert "cli" in str(exc), f"unexpected cli error: {{exc}}"
    else:
        raise AssertionError("cli imported without [cli] extra")

if {has_web!r}:
    try:
        importlib.import_module("{module_name}.web")
    except ModuleNotFoundError as exc:
        assert "web" in str(exc), f"unexpected web error: {{exc}}"
    else:
        raise AssertionError("web imported without [web] extra")
"""
    _run([str(py), "-c", script])

    example = ROOT / "examples" / "minimal.py"
    if example.exists():
        _run([str(py), str(example)])

    if has_cli and cli_bin_name:
        cli_bin = _venv_bin(venv_dir, cli_bin_name)
        res = _run([str(cli_bin), "--version"], check=False)
        _require(
            res.returncode == 1,
            f"expected {cli_bin_name} without [cli] extra to exit 1, got {res.returncode}",
        )
        _require(
            "cli" in res.stderr.lower(),
            f"expected helpful [cli] message on stderr, got: {res.stderr!r}",
        )


def _smoke_cli_extra(wheel: Path, *, cli_bin_name: str, scratch: Path) -> None:
    venv_dir = scratch / "venv-cli"
    _run(["uv", "venv", "--python", sys.executable, str(venv_dir)])
    py = _venv_python(venv_dir)
    _run(["uv", "pip", "install", "--python", str(py), f"{wheel}[cli]"])
    cli_bin = _venv_bin(venv_dir, cli_bin_name)
    _run([str(cli_bin), "--version"])
    _run([str(cli_bin), "doctor", "--json"])


def _smoke_web_extra(wheel: Path, *, module_name: str, scratch: Path) -> None:
    venv_dir = scratch / "venv-web"
    _run(["uv", "venv", "--python", sys.executable, str(venv_dir)])
    py = _venv_python(venv_dir)
    _run(["uv", "pip", "install", "--python", str(py), f"{wheel}[web]"])
    _run(
        [
            str(py),
            "-c",
            (
                f"from {module_name}.web import create_app; "
                "app = create_app(); "
                "paths = set(app.openapi()['paths']); "
                "assert '/healthz' in paths and '/readyz' in paths"
            ),
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-only",
        action="store_true",
        help="Skip [cli] and [web] extra install smoke tests (used by check-removable).",
    )
    args = parser.parse_args()

    _dist_name, module_name, scripts, extras = _project_info(ROOT)
    has_cli = (ROOT / "src" / module_name / "cli").is_dir()
    has_web = (ROOT / "src" / module_name / "web").is_dir()
    cli_bin_name = next(iter(scripts), None)

    with tempfile.TemporaryDirectory(prefix="pack-check-") as tmp:
        scratch = Path(tmp)
        dist_dir = scratch / "dist"
        dist_dir.mkdir()

        print("==> Building wheel and sdist...")
        _run(["uv", "build", "--out-dir", str(dist_dir)])
        wheels = sorted(dist_dir.glob("*.whl"))
        sdists = sorted(dist_dir.glob("*.tar.gz"))
        _require(len(wheels) == 1, f"expected 1 wheel, found {wheels}")
        _require(len(sdists) == 1, f"expected 1 sdist, found {sdists}")
        wheel, sdist = wheels[0], sdists[0]

        print("==> Checking dist metadata (twine)...")
        _run(["uv", "run", "--no-sync", "twine", "check", str(wheel), str(sdist)])

        print("==> Inspecting wheel and sdist contents...")
        _inspect_wheel(wheel, module_name, extras)
        _inspect_sdist(sdist, module_name)

        print("==> Smoke testing base-only wheel install (zero extras)...")
        _smoke_base_install(
            wheel,
            module_name=module_name,
            has_cli=has_cli,
            has_web=has_web,
            cli_bin_name=cli_bin_name,
            scratch=scratch,
        )

        print("==> Smoke testing base-only sdist install (zero extras)...")
        _smoke_base_install(
            sdist,
            module_name=module_name,
            has_cli=has_cli,
            has_web=has_web,
            cli_bin_name=cli_bin_name,
            scratch=scratch,
        )

        if not args.base_only:
            if has_cli and cli_bin_name and "cli" in extras:
                print("==> Smoke testing [cli] extra wheel install...")
                _smoke_cli_extra(wheel, cli_bin_name=cli_bin_name, scratch=scratch)
            if has_web and "web" in extras:
                print("==> Smoke testing [web] extra wheel install...")
                _smoke_web_extra(wheel, module_name=module_name, scratch=scratch)

    print("PASS: pack-check verified wheel, sdist, metadata, and isolated installs.")


if __name__ == "__main__":
    main()
