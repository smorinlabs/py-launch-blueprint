"""Mechanical library-isolation, public-API, and negative-probe boundary tests (ADR 0020).

Mirrors ts-launch-blueprint/tests/boundaries.test.ts and
rs-launch-blueprint/tests/workspace_edges.rs + tests/library_api_contract.rs:

1. Public API contract: locks exact ``__all__`` exports on both the root
   package facade and ``core``, and keeps ``tach.toml`` ``[[interfaces]]``
   synchronized with ``core.__all__``.
2. AST dependency & leak scan: parses every Python file under ``core/``
   (including dynamic ``importlib.import_module`` calls) to enforce strict
   third-party allow-lists and zero CLI/web/logging-sink leaks.
3. Extras & ``tach.toml`` sync: verifies base ``dependencies == {"pydantic"}``,
   extra subset invariants, and that every ``tach.toml`` ``[external].exclude``
   entry traces back to a declared optional extra.
4. Negative-probe boundary tests: copies the repo to ``tmp_path``, injects
   forbidden imports, and proves ``ruff``, ``lint-imports``, and ``tach check``
   all fail loudly rather than silently passing.
5. API compatibility runner unit checks for ``scripts/check_api_compat.py``.
"""

from __future__ import annotations

import ast
import importlib
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

import py_launch_blueprint
import py_launch_blueprint.core as core_pkg

ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = ROOT / "src" / "py_launch_blueprint"
CORE_ROOT = SRC_ROOT / "core"

STDLIB = frozenset(sys.stdlib_module_names)

#: Per-file optional third-party imports allowed inside core/ (lazy/guarded).
ALLOWED_CORE_THIRD_PARTY_BY_FILE: dict[str, frozenset[str]] = {
    "adapters/py_api.py": frozenset({"pydantic", "requests"}),
    "config.py": frozenset({"tomli_w"}),
}
ALLOWED_CORE_THIRD_PARTY_DEFAULT: frozenset[str] = frozenset({"pydantic"})

#: Forbidden CLI/web/observability tokens anywhere in core/ source files.
FORBIDDEN_CORE_TOKENS: tuple[str, ...] = (
    "CLIResult",
    "rich_link",
    "ExitCode",
    "exit_code",
    "--token",
    "opentelemetry",
    "structlog",
    "fastapi",
    "uvicorn",
    "starlette",
    "click",
    "rich.console",
    "rich.markup",
    "rich.table",
)


def _req_name(spec: str) -> str:
    match = re.match(r"^([A-Za-z0-9._-]+)", spec.strip())
    assert match, f"could not parse requirement {spec!r}"
    return match.group(1).lower().replace("_", "-")


def _import_to_dist_candidates(mod: str) -> set[str]:
    norm = mod.lower().replace("_", "-")
    return {norm, mod.lower()}


# -- 1. Public API & tach interface parity ------------------------------------


def test_root_facade_and_core_all_exports_resolve():
    assert hasattr(py_launch_blueprint, "__all__")
    assert hasattr(core_pkg, "__all__")

    root_all = set(py_launch_blueprint.__all__)
    core_all = set(core_pkg.__all__)

    for name in root_all:
        assert hasattr(py_launch_blueprint, name), f"missing root export: {name}"
    for name in core_all:
        assert hasattr(core_pkg, name), f"missing core export: {name}"

    # Root facade re-exports the library core API plus composition helpers.
    expected_root_extras = {
        "__version__",
        "Core",
        "DEFAULT_TIMEOUT",
        "build_projects_service",
        "create_core",
    }
    assert expected_root_extras.issubset(root_all)
    # Core never leaks CLI or web symbols.
    for forbidden in ("CLIResult", "ExitCode", "cli", "create_app", "rich_link"):
        assert forbidden not in root_all
        assert forbidden not in core_all


def test_tach_core_interface_matches_core_all():
    tach = tomllib.loads((ROOT / "tach.toml").read_text(encoding="utf-8"))
    public_interfaces = [
        iface
        for iface in tach.get("interfaces", [])
        if iface.get("from") == ["py_launch_blueprint.core"]
        and not iface.get("visibility")
    ]
    assert len(public_interfaces) == 1
    assert set(public_interfaces[0]["expose"]) == set(core_pkg.__all__)


# -- 2. AST dependency & source-leak scan in core/ ----------------------------


def _iter_imported_roots(tree: ast.AST) -> list[tuple[str, int]]:
    """Return ``(full_module_name, lineno)`` for static and dynamic imports."""
    found: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((alias.name, node.lineno))
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                found.append((node.module, node.lineno))
        elif isinstance(node, ast.Call):
            # Catch dynamic importlib.import_module("...") calls too.
            func = node.func
            is_import_module = (
                isinstance(func, ast.Attribute) and func.attr == "import_module"
            ) or (isinstance(func, ast.Name) and func.id == "import_module")
            if is_import_module and node.args:
                arg0 = node.args[0]
                if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                    found.append((arg0.value, node.lineno))
    return found


def test_core_imports_strictly_within_allowlist():
    for py_file in sorted(CORE_ROOT.rglob("*.py")):
        rel = py_file.relative_to(CORE_ROOT).as_posix()
        allowed_ext = ALLOWED_CORE_THIRD_PARTY_BY_FILE.get(
            rel, ALLOWED_CORE_THIRD_PARTY_DEFAULT
        )
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for mod, lineno in _iter_imported_roots(tree):
            top = mod.split(".")[0]
            if mod == "py_launch_blueprint" or (
                top == "py_launch_blueprint"
                and not mod.startswith("py_launch_blueprint.core")
            ):
                raise AssertionError(
                    f"core/{rel}:{lineno} imports outside core: {mod!r}"
                )
            if top == "py_launch_blueprint" or top in STDLIB:
                continue
            assert top in allowed_ext, (
                f"core/{rel}:{lineno} imports disallowed third-party package {top!r} "
                f"(allowed: {sorted(allowed_ext)})"
            )


def test_core_contains_zero_cli_web_or_logging_sink_tokens():
    assert not (CORE_ROOT / "ruff.toml").exists(), "ruff.toml must not live in core/"
    assert not (CORE_ROOT / "format.py").exists(), "format.py moved to cli/format.py"
    assert not (CORE_ROOT / "logging.py").exists(), (
        "logging.py moved to package logging"
    )

    for py_file in sorted(CORE_ROOT.rglob("*.py")):
        rel = py_file.relative_to(CORE_ROOT).as_posix()
        text = py_file.read_text(encoding="utf-8")
        for token in FORBIDDEN_CORE_TOKENS:
            assert token not in text, f"forbidden token {token!r} found in core/{rel}"


# -- 3. pyproject.toml extras & tach.toml sync --------------------------------


def test_pyproject_base_dependencies_and_extras_invariants():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = pyproject["project"]
    base = {_req_name(r) for r in project["dependencies"]}
    assert base == {"pydantic"}, f"expected pydantic-only base deps, got {base}"

    extras = {
        name: {_req_name(r) for r in specs}
        for name, specs in project["optional-dependencies"].items()
    }
    assert set(extras) == {"http", "config", "logging", "cli", "web", "otel", "all"}
    assert extras["http"] == {"requests"}
    assert extras["config"] == {"tomli-w"}
    assert extras["logging"] == {"structlog"}
    assert extras["http"] <= extras["cli"]
    assert extras["config"] <= extras["cli"]
    assert extras["logging"] <= extras["cli"]
    assert extras["http"] <= extras["web"]
    assert extras["logging"] <= extras["web"]
    assert extras["all"] == (extras["cli"] | extras["web"] | extras["otel"])


def test_tach_external_exclude_traces_to_declared_optional_extras():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    tach = tomllib.loads((ROOT / "tach.toml").read_text(encoding="utf-8"))

    declared_optional = {
        _req_name(spec)
        for specs in pyproject["project"]["optional-dependencies"].values()
        for spec in specs
    }
    # Starlette is a direct transitive dependency of FastAPI (`web` extra).
    allowed_names = declared_optional | {"starlette"}

    for excluded in tach.get("external", {}).get("exclude", []):
        candidates = _import_to_dist_candidates(excluded)
        assert candidates & allowed_names, (
            f"tach.toml [external].exclude entry {excluded!r} is not declared "
            "in pyproject.toml [project.optional-dependencies]"
        )


def _file_to_module_path(src_dir: Path, py_file: Path) -> str:
    rel = py_file.relative_to(src_dir).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _check_tach_module_external_deps(repo_root: Path) -> list[str]:
    """Enforce every ``[[modules]].depends_on_external`` allow-list in ``tach.toml``.

    Tach 0.35.x short-circuits entries in ``[external].exclude`` before checking
    per-module ``depends_on_external``. This AST scan closes that gap across
    every module under ``src/`` so optional-extra imports (e.g. ``requests``)
    are still restricted to the specific modules that declare them.
    """
    src_dir = repo_root / "src"
    pkg_root = src_dir / "py_launch_blueprint"
    tach = tomllib.loads((repo_root / "tach.toml").read_text(encoding="utf-8"))
    modules = {
        m["path"]: set(m.get("depends_on_external", []))
        for m in tach.get("modules", [])
    }

    violations: list[str] = []
    for py_file in sorted(pkg_root.rglob("*.py")):
        mod_path = _file_to_module_path(src_dir, py_file)
        matches = [m for m in modules if mod_path == m or mod_path.startswith(f"{m}.")]
        if not matches:
            violations.append(
                f"{py_file.relative_to(repo_root)}: not covered by any tach.toml module"
            )
            continue
        owner = max(matches, key=len)
        allowed = modules[owner]
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for imported, lineno in _iter_imported_roots(tree):
            top = imported.split(".")[0]
            if top == "py_launch_blueprint" or top in STDLIB:
                continue
            if top not in allowed:
                violations.append(
                    f"{py_file.relative_to(repo_root)}:{lineno} ({owner}) "
                    f"imports disallowed external package {top!r} "
                    f"(allowed: {sorted(allowed)})"
                )
    return violations


def test_all_modules_respect_tach_depends_on_external():
    violations = _check_tach_module_external_deps(ROOT)
    assert violations == [], "\n".join(violations)


# -- 4. Negative-probe boundary tests (proves linters actually fail) ----------


def _copy_for_probe(tmp_path: Path) -> Path:
    dest = tmp_path / "repo"
    dest.mkdir()
    shutil.copy2(ROOT / "pyproject.toml", dest / "pyproject.toml")
    shutil.copy2(ROOT / "tach.toml", dest / "tach.toml")
    shutil.copytree(
        ROOT / "src",
        dest / "src",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".ruff_cache"),
    )
    return dest


def _run_tool(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    import os

    exe = shutil.which(args[0])
    assert exe is not None, f"required tool not on PATH: {args[0]}"
    env = os.environ.copy()
    # Ensure import-linter resolves the scratch copy's src/ ahead of the
    # editable install in .venv.
    env["PYTHONPATH"] = str(cwd / "src")
    extra_args = ["--no-cache"] if args[0] == "lint-imports" else []
    return subprocess.run(  # noqa: S603 - explicit local dev tools
        [exe, *args[1:], *extra_args],
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def test_negative_probe_core_importing_rich_blocked(tmp_path):
    repo = _copy_for_probe(tmp_path)
    models = repo / "src" / "py_launch_blueprint" / "core" / "models.py"
    models.write_text(
        models.read_text(encoding="utf-8") + "\nimport rich  # noqa: F401\n",
        encoding="utf-8",
    )

    ruff = _run_tool(repo, "ruff", "check", "src/py_launch_blueprint/core/models.py")
    assert ruff.returncode != 0
    assert "TID251" in ruff.stdout

    imp = _run_tool(repo, "lint-imports")
    assert imp.returncode != 0


def test_negative_probe_undeclared_external_import_blocked_by_tach(tmp_path):
    repo = _copy_for_probe(tmp_path)
    models = repo / "src" / "py_launch_blueprint" / "core" / "models.py"
    models.write_text(
        models.read_text(encoding="utf-8") + "\nimport httpx  # noqa: F401\n",
        encoding="utf-8",
    )

    ruff = _run_tool(repo, "ruff", "check", "src/py_launch_blueprint/core/models.py")
    assert ruff.returncode != 0
    assert "TID251" in ruff.stdout

    tach_ext = _run_tool(repo, "tach", "check-external")
    assert tach_ext.returncode != 0
    assert "httpx" in tach_ext.stdout + tach_ext.stderr


def test_negative_probe_cli_deep_core_import_blocked_by_tach_interface(tmp_path):
    repo = _copy_for_probe(tmp_path)
    cli_main = repo / "src" / "py_launch_blueprint" / "cli" / "main.py"
    cli_main.write_text(
        cli_main.read_text(encoding="utf-8")
        + "\nfrom py_launch_blueprint.core.models import Project as _Leak  # noqa: F401\n",
        encoding="utf-8",
    )

    tach = _run_tool(repo, "tach", "check")
    assert tach.returncode != 0
    assert "not part of the public interface" in tach.stdout + tach.stderr


def test_negative_probe_cli_direct_adapter_import_blocked(tmp_path):
    repo = _copy_for_probe(tmp_path)
    cli_main = repo / "src" / "py_launch_blueprint" / "cli" / "main.py"
    cli_main.write_text(
        cli_main.read_text(encoding="utf-8")
        + "\nfrom py_launch_blueprint.core.adapters.py_api import DEFAULT_TIMEOUT as _T  # noqa: F401\n",
        encoding="utf-8",
    )

    imp = _run_tool(repo, "lint-imports")
    assert imp.returncode != 0

    tach = _run_tool(repo, "tach", "check")
    assert tach.returncode != 0


def test_negative_probe_core_importing_cli_blocked(tmp_path):
    repo = _copy_for_probe(tmp_path)
    diag = repo / "src" / "py_launch_blueprint" / "core" / "diagnostics.py"
    diag.write_text(
        diag.read_text(encoding="utf-8")
        + "\nfrom py_launch_blueprint.cli import main as _cli_main  # noqa: F401\n",
        encoding="utf-8",
    )

    imp = _run_tool(repo, "lint-imports")
    assert imp.returncode != 0

    tach = _run_tool(repo, "tach", "check")
    assert tach.returncode != 0


def test_negative_probe_composition_importing_requests_blocked(tmp_path):
    repo = _copy_for_probe(tmp_path)
    # Baseline copy is clean: HTTP adapter may import requests, composition may not.
    assert _check_tach_module_external_deps(repo) == []

    comp = repo / "src" / "py_launch_blueprint" / "composition.py"
    comp.write_text(
        comp.read_text(encoding="utf-8") + "\nimport requests  # noqa: F401\n",
        encoding="utf-8",
    )

    violations = _check_tach_module_external_deps(repo)
    assert len(violations) == 1
    assert "composition.py" in violations[0]
    assert "'requests'" in violations[0]


# -- 5. check_api_compat.py baseline & skip behavior --------------------------


def _load_check_api_compat():
    spec = importlib.util.spec_from_file_location(
        "check_api_compat_test", ROOT / "scripts" / "check_api_compat.py"
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _init_git_repo(repo: Path) -> None:
    git = shutil.which("git")
    assert git is not None
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.email", "test@example.com"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run([git, *args], cwd=repo, check=True)  # noqa: S603


def _git_commit_all(repo: Path, message: str) -> None:
    git = shutil.which("git")
    assert git is not None
    subprocess.run([git, "add", "-A"], cwd=repo, check=True)  # noqa: S603
    subprocess.run(  # noqa: S603
        [git, "commit", "-q", "-m", message], cwd=repo, check=True
    )


def test_check_api_compat_skips_cleanly_when_no_baseline_tag(tmp_path):
    # Initialize an untagged copy of the repo (like a freshly stamped press child).
    repo = _copy_for_probe(tmp_path)
    _init_git_repo(repo)
    mod = _load_check_api_compat()

    assert mod.find_baseline_tag("py_launch_blueprint", root=repo) is None
    assert mod.BREAKING_COMMIT_RE.search("feat!: drop CLIResult from core")
    assert mod.BREAKING_COMMIT_RE.search("feat: x\n\nBREAKING CHANGE: removed")
    assert not mod.BREAKING_COMMIT_RE.search("feat: add create_core helper")


def test_check_api_compat_ignores_divergent_tags_and_excludes_head(tmp_path):
    git = shutil.which("git")
    assert git is not None
    mod = _load_check_api_compat()

    repo = tmp_path / "demo_repo"
    pkg_dir = repo / "src" / "demo_pkg"
    (pkg_dir / "core").mkdir(parents=True)
    (pkg_dir / "__init__.py").write_text(
        '__all__ = ["hello"]\ndef hello() -> str:\n    return "hi"\n',
        encoding="utf-8",
    )
    (pkg_dir / "core" / "__init__.py").write_text("", encoding="utf-8")
    (pkg_dir / "core" / "_version.py").write_text(
        'VERSION = "5.0.0"\n', encoding="utf-8"
    )

    _init_git_repo(repo)
    _git_commit_all(repo, "feat: initial library-first layout")
    subprocess.run([git, "tag", "v5.0.0"], cwd=repo, check=True)  # noqa: S603

    # Create a divergent branch with a higher-versioned tag v6.0.0.
    subprocess.run([git, "checkout", "-q", "-b", "other"], cwd=repo, check=True)  # noqa: S603
    (pkg_dir / "core" / "_version.py").write_text(
        'VERSION = "6.0.0"\n', encoding="utf-8"
    )
    _git_commit_all(repo, "feat: divergent release")
    subprocess.run([git, "tag", "v6.0.0"], cwd=repo, check=True)  # noqa: S603

    # Return to main, make a new commit, and tag HEAD as v5.1.0.
    subprocess.run([git, "checkout", "-q", "main"], cwd=repo, check=True)  # noqa: S603
    (pkg_dir / "core" / "_version.py").write_text(
        'VERSION = "5.1.0"\n', encoding="utf-8"
    )
    _git_commit_all(repo, "feat: minor bump on main")
    subprocess.run([git, "tag", "v5.1.0"], cwd=repo, check=True)  # noqa: S603

    # Divergent v6.0.0 must never be picked; exclude_head skips v5.1.0 on HEAD.
    assert mod.find_baseline_tag("demo_pkg", root=repo) == "v5.1.0"
    assert mod.find_baseline_tag("demo_pkg", root=repo, exclude_head=True) == "v5.0.0"


def test_check_api_compat_never_waives_execution_errors(tmp_path):
    git = shutil.which("git")
    assert git is not None
    mod = _load_check_api_compat()

    repo = tmp_path / "waiver_repo"
    pkg_dir = repo / "src" / "demo_pkg"
    (pkg_dir / "core").mkdir(parents=True)
    (pkg_dir / "__init__.py").write_text(
        '__all__ = ["keep", "drop_me"]\n'
        "def keep() -> int:\n    return 1\n"
        "def drop_me() -> int:\n    return 2\n",
        encoding="utf-8",
    )
    (pkg_dir / "core" / "__init__.py").write_text("", encoding="utf-8")
    (pkg_dir / "core" / "_version.py").write_text(
        'VERSION = "1.0.0"\n', encoding="utf-8"
    )

    _init_git_repo(repo)
    _git_commit_all(repo, "feat: v1.0.0")
    subprocess.run([git, "tag", "v1.0.0"], cwd=repo, check=True)  # noqa: S603

    # Introduce a declared breaking change by removing drop_me.
    (pkg_dir / "__init__.py").write_text(
        '__all__ = ["keep"]\ndef keep() -> int:\n    return 1\n',
        encoding="utf-8",
    )
    _git_commit_all(repo, "feat!: remove drop_me")

    # Without waiver -> exit 1 (breaking change).
    assert mod.check_api_compat("demo_pkg", root=repo, against="v1.0.0") == 1
    # With waiver + declared feat!: commit -> exit 0.
    assert (
        mod.check_api_compat(
            "demo_pkg",
            root=repo,
            against="v1.0.0",
            allow_declared_breaking=True,
        )
        == 0
    )
    # Tool / Git worktree execution failure (invalid ref) -> exit 2, NEVER waived.
    assert (
        mod.check_api_compat(
            "demo_pkg",
            root=repo,
            against="nonexistent-ref",
            allow_declared_breaking=True,
        )
        == 2
    )


@pytest.mark.parametrize(
    "extra_mod",
    [
        "fastapi",
        "fastapi_pagination",
        "pydantic_settings",
        "prometheus_fastapi_instrumentator",
        "starlette",
        "structlog",
    ],
)
def test_web_init_guard_reports_missing_extra(extra_mod, monkeypatch):
    import builtins

    real_import = builtins.__import__

    def _block(name, *args, **kwargs):
        if name == extra_mod or name.startswith(f"{extra_mod}."):
            raise ModuleNotFoundError(f"No module named '{extra_mod}'", name=extra_mod)
        return real_import(name, *args, **kwargs)

    # Clear cached web modules so re-importing exercises web/__init__.py's guard.
    for mod_name in list(sys.modules):
        if mod_name == "py_launch_blueprint.web" or mod_name.startswith(
            "py_launch_blueprint.web."
        ):
            monkeypatch.delitem(sys.modules, mod_name, raising=False)
    monkeypatch.setattr(builtins, "__import__", _block)

    with pytest.raises(ModuleNotFoundError, match=r"py-launch-blueprint\[web\]"):
        importlib.import_module("py_launch_blueprint.web")
