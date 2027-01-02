"""Live acceptance: press committed template content, then use the new project.

Run with ``uv run --locked --extra web pytest tests/bootstrap -m live -s``.
Requires the native toolchain and network access for dependency regeneration.
No GitHub repository is created; the local origin models a template instance.
"""

from __future__ import annotations

import io
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import tarfile
import time
import tomllib
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.live
PERSON = {
    "owner": "example-labs",
    "author": "Example Maintainer",
    "email": "maintainer@example.com",
}
# CI runs each set as its own job: see .github/workflows/bootstrap-acceptance.yml.
NAME_SETS = {
    # The package name is the repository name with underscores, as in the template.
    "same-shape": {
        "package_name": "harbor_sample",
        "repo_name": "harbor-sample",
        "app_name": "harborctl",
        "display_name": "Harbor Sample",
    },
    # No name can be derived from another one, and none is a dictionary word.
    "unrelated": {
        "package_name": "quartzly_ledger",
        "repo_name": "beaconry-service-monorepo",
        "app_name": "orbitctl",
        "display_name": "Maplewick Desk",
        "author": "Quillon Vexley",
    },
    # The new-python-project skill's own defaults for a one-word repository name.
    "one-word": {
        "package_name": "zephyr",
        "repo_name": "zephyr",
        "app_name": "zephyr",
        "display_name": "Zephyr",
    },
}


def _run(cwd, *command):
    print(f"\n{cwd}\n$ {shlex.join(command)}", flush=True)
    result = subprocess.run(  # noqa: S603 — explicit acceptance commands
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
        timeout=240,
    )
    print(result.stdout + result.stderr, flush=True)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def _toml(path):
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _snapshot(target):
    return {
        str(path.relative_to(target)): path.read_bytes()
        for base in ("src", "tests")
        for path in (target / base).rglob("*")
        if path.is_file()
    }


# A complete bootstrap includes dependency regeneration and another test suite.
@pytest.mark.timeout(300)
@pytest.mark.parametrize("name_set", NAME_SETS)
def test_committed_blueprint_generates_a_usable_project(tmp_path, name_set):
    identity = PERSON | NAME_SETS[name_set]
    package, app = identity["package_name"], identity["app_name"]
    executables = {name: shutil.which(name) for name in ("git", "uv", "just")}
    assert all(executables.values()), executables
    git, uv, just = (executables[name] for name in executables)
    # Resolve once outside uv.lock. Preview and apply must use the same binary.
    tool = (uv, "tool", "run", "--prerelease", "disallow", "--from")
    query = (
        uv,
        "tool",
        "run",
        "--prerelease",
        "disallow",
        "--isolated",
        "--refresh-package",
        "template-press",
        "--from",
    )
    version = _run(ROOT, *query, "template-press<8", "press", "--version").strip()
    match = re.fullmatch(r"press (\d+\.\d+\.\d+)", version)
    assert match, version
    press = (*tool, f"template-press=={match[1]}", "press")
    target = tmp_path / identity["repo_name"]
    target.mkdir()
    source_commit = _run(ROOT, git, "rev-parse", "HEAD").strip()
    archive = subprocess.run(  # noqa: S603 — fixed Git archive invocation
        [git, "archive", "--format=tar", source_commit],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:
        source.extractall(target, filter="data")
    expected_difftree = (
        target / ".github/workflows/difftree-pr-comment.yml"
    ).read_text(encoding="utf-8")
    _run(target, git, "init", "--initial-branch=main")
    _run(target, git, "config", "user.name", "Bootstrap Acceptance")
    _run(target, git, "config", "user.email", "acceptance@example.org")
    _run(target, git, "add", "--all")
    _run(target, git, "commit", "-m", "test: instantiate committed blueprint")
    _run(
        target,
        git,
        "remote",
        "add",
        "origin",
        f"https://github.com/{identity['owner']}/{identity['repo_name']}.git",
    )

    # Git cleanup must retain tracked files, even if an ignore pattern matches.
    tracked = target / "tests/__pycache__/tracked-control.pyc"
    tracked.parent.mkdir(exist_ok=True)
    tracked.write_bytes(b"tracked control\n")
    future_plan = target / "projects/P08-acceptance-control.md"
    future_plan.write_text("# Independent planning record\n", encoding="utf-8")
    _run(target, git, "add", "--force", str(tracked.relative_to(target)))
    _run(target, git, "add", str(future_plan.relative_to(target)))
    _run(target, git, "commit", "-m", "test: add tracked cleanup control")
    ignored = target / "src/py_launch_blueprint/__pycache__/ignored-control.pyc"
    ignored.parent.mkdir(exist_ok=True)
    ignored.write_bytes(b"ignored control\n")
    unignored = target / "tests/local-control.txt"
    unignored.write_bytes(b"unignored control\n")
    before = _snapshot(target)
    _run(target, *press, "check-tools", "--target", ".")
    _run(target, *press, "clean", "--target", ".", "--show")
    assert _snapshot(target) == before
    _run(target, *press, "clean", "--target", ".")
    assert not ignored.exists()
    assert tracked.read_bytes() == b"tracked control\n"
    assert unignored.read_bytes() == b"unignored control\n"
    assert _snapshot(target) == {
        path: data
        for path, data in before.items()
        if path != str(ignored.relative_to(target))
    }
    unignored.unlink()
    _run(target, git, "rm", str(tracked.relative_to(target)))
    _run(target, git, "commit", "-m", "test: finish cleanup controls")

    answers = tmp_path / "answers.toml"
    answers.write_text(
        "[answers]\n"
        + "".join(f"{key} = {json.dumps(value)}\n" for key, value in identity.items()),
        encoding="utf-8",
    )
    _run(
        target,
        *press,
        "rebrand",
        "--target",
        ".",
        "--config",
        str(answers),
        "--dry-run",
    )
    assert not _run(target, git, "status", "--porcelain")
    _run(target, *press, "rebrand", "--target", ".", "--config", str(answers))

    receipt = _toml(target / "press/press-receipt.toml")["press"]
    assert receipt["verified"] is True
    assert receipt["from"] == _toml(ROOT / "press/press-source.toml")["identity"]
    assert receipt["to"] == identity
    assert set(receipt["origin_named_destination"]) == {"owner", "repo_name"}
    assert _toml(target / "press/press-source.toml")["identity"] == identity
    assert _toml(target / "pyproject.toml")["project"]["version"] == "0.1.0"
    assert json.loads((target / ".release-please-manifest.json").read_text()) == {
        ".": "0.1.0"
    }
    expected_release = json.loads((ROOT / "release-please-config.json").read_text())
    expected_release.pop("bootstrap-sha", None)
    expected_release["packages"]["."]["package-name"] = identity["package_name"]
    assert json.loads((target / "release-please-config.json").read_text()) == (
        expected_release
    )
    editable = [
        p
        for p in _toml(target / "uv.lock")["package"]
        if p.get("source") == {"editable": "."}
    ]
    assert len(editable) == 1 and editable[0]["version"] == "0.1.0"
    assert not (target / "src/py_launch_blueprint").exists()
    assert (target / "src" / package).is_dir()
    for removed in (
        "research",
        "docs/research",
        "docs/superpowers",
        "prototypes/press_tui",
        ".claude/skills/new-python-project/SKILL.md",
        "tests/bootstrap",
        ".github/workflows/bootstrap-acceptance.yml",
        ".github/workflows/update-contributors.yml",
        "CONTRIBUTORS.md",
        ".contributors.yml",
        ".contributors.jsonl",
        "tests/meta/test_bootstrap_skill.py",
        "tests/meta/test_bootstrap_acceptance.py",
    ):
        assert not (target / removed).exists(), removed
    difftree_workflow = target / ".github/workflows/difftree-pr-comment.yml"
    assert difftree_workflow.is_file()
    difftree_text = difftree_workflow.read_text(encoding="utf-8")
    assert "uses: smorinlabs/difftree-action@v0" in difftree_text
    assert difftree_text == expected_difftree
    assert (target / ".agents/skills/new-python-project").is_dir()
    assert not (target / "projects").exists()
    for page, stub in (
        ("PROJECTS.md", "projects.md"),
        ("docs/source/index.md", "docs-index.md"),
        ("docs/source/about/philosophy.md", "project-philosophy.md"),
        ("docs/source/tutorials/full_project_setup.md", "application-setup.md"),
        ("docs/skills/new-python-project.md", "bootstrap-provenance.md"),
    ):
        assert (target / page).read_text() == (
            target / "press/stubs" / stub
        ).read_text()
    # The project-harness `project-add` skill appends bullet rows under this
    # heading, so a generated trunk must use it rather than a table.
    trunk = (target / "PROJECTS.md").read_text()
    assert "\n## Project index\n" in trunk
    assert "| ID " not in trunk
    provenance = target / "docs/skills/new-python-project.md"
    for link in ("../../press/press-receipt.toml", "../PROJECT_SETUP.md"):
        assert f"]({link})" in provenance.read_text()
        assert (provenance.parent / link).is_file()
    for pointer in ("README.md", "docs/POST_INIT.md"):
        assert "PROJECT_SETUP.md" in (target / pointer).read_text()
    assert (target / "docs/PROJECT_SETUP.md").is_file()
    contributor_guide = (target / "docs/source/contributing/index.md").read_text()
    assert "Contributor automation is optional." in contributor_guide
    assert "just contributors" in contributor_guide
    assert "/blob/main/CONTRIBUTORS.md)" not in contributor_guide
    assert "does not install a workflow" in contributor_guide
    llms = (target / "llms.txt").read_text()
    contributor_url = (
        f"https://github.com/{identity['owner']}/{identity['repo_name']}"
        "/blob/main/docs/source/contributing/index.md"
    )
    assert f"]({contributor_url})" in llms
    assert "/blob/main/CONTRIBUTORS.md)" not in llms
    design = (target / "docs/source/about/design_decisions.md").read_text()
    assert "Rebranding retires the executable skill" in design
    assert ".claude/skills/new-python-project/SKILL.md" not in design
    assert (target / ".claude/skills/new-python-project/README.md").is_file()
    assert (target / "press/stubs/readme.md").read_text() == (
        target / "README.md"
    ).read_text()

    _run(target, uv, "run", "--locked", "ruff", "format", ".")
    _run(target, just, "setup")
    tooling = json.loads((target / "package.json").read_text())
    source_tooling = json.loads((ROOT / "package.json").read_text())
    assert (
        tooling["devDependencies"]["release-please"]
        == (source_tooling["devDependencies"]["release-please"])
    )
    for release_file in (
        "scripts/release_commits.cjs",
        "scripts/release_please.cjs",
        "scripts/run-release-tests.sh",
        "tests/release/release_runner_guards.test.js",
        "tests/release/release_runner_lifecycle.test.js",
        "tests/release/release_runner_preview.test.js",
    ):
        assert (target / release_file).is_file()
    assert [p.name for p in (target / "projects").iterdir()] == [".gitkeep"]
    _run(target, git, "add", "--all")
    _run(target, git, "diff", "--cached", "--check")
    _run(target, just, "check")
    _run(target, *press, "verify", "--target", ".")
    _run(target, uv, "run", "--locked", "press", "verify", "--target", ".")
    _run(target, uv, "lock", "--check")
    _run(target, git, "commit", "-m", "feat: initialize application")
    # Read the generated project's committed history with an offline GitHub
    # transport. The normal runner owns file reads and preview construction.
    bun = shutil.which("bun")
    assert bun
    preview_script = """
const {runRelease} = require('./scripts/release_please.cjs');
const {quiet} = require('./tests/release/helpers.cjs');
const github = {
    repository: {owner: 'OWNER', repo: 'REPO', defaultBranch: 'main'},
    async *releaseIterator() {},
    async *tagIterator() {},
    async *pullRequestIterator() {},
};
runRelease({github, logger: quiet}).then(result => console.log(JSON.stringify(result)));
""".replace("OWNER", identity["owner"]).replace("REPO", identity["repo_name"])
    preview = json.loads(_run(target, bun, "-e", preview_script))
    assert preview["mode"] == "preview"
    assert preview["cutoff"] is None
    assert preview["source"] == _run(target, git, "rev-parse", "HEAD").strip()
    assert preview["pullRequests"][0]["version"] == "0.2.0"
    assert package in preview["pullRequests"][0]["branch"]
    assert "initialize application" in preview["pullRequests"][0]["body"]
    docs_output = tmp_path / "generated-docs"
    _run(
        target,
        uv,
        "run",
        "--locked",
        "--group",
        "docs",
        "--extra",
        "cli",
        "--extra",
        "web",
        "sphinx-build",
        "-W",
        "-b",
        "html",
        "docs/source",
        str(docs_output),
    )
    home_page = (docs_output / "index.html").read_text(encoding="utf-8")
    assert "Application documentation" in home_page
    assert "Production-Ready Python Project Template" not in home_page
    tutorial = (docs_output / "tutorials/full_project_setup.html").read_text(
        encoding="utf-8"
    )
    assert "Application setup" in tutorial
    assert "Set up the development environment" in tutorial
    assert "end-to-end setup of a new project" not in tutorial
    _run(target, just, "pack-check")
    _run(target, just, "api-check")
    _run(target, uv, "build")
    assert list((target / "dist").glob(f"{package}-0.1.0-*.whl"))
    assert list((target / "dist").glob(f"{package}-0.1.0.tar.gz"))
    help_output = _run(target, uv, "run", "--locked", "--extra", "cli", app, "--help")
    assert app in help_output
    assert "0.1.0" in _run(
        target, uv, "run", "--locked", "--extra", "cli", app, "--version"
    )

    # Exercise the installed web entry point over a real loopback HTTP socket.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    python = (
        target / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    with (tmp_path / "web.log").open("w+") as log:
        server = subprocess.Popen(  # noqa: S603 — local generated app
            [
                str(python),
                "-m",
                "uvicorn",
                f"{package}.web.app:create_app",
                "--factory",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--timeout-graceful-shutdown",
                "5",
            ],
            cwd=target,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                assert server.poll() is None, "web server exited before readiness"
                try:
                    with urlopen(
                        f"http://127.0.0.1:{port}/healthz", timeout=1
                    ) as response:
                        health = json.load(response)
                    break
                except (URLError, TimeoutError):
                    time.sleep(0.1)
            else:
                pytest.fail("web server did not become ready")
            assert health["status"] == "ok"
            assert health["version"] == "0.1.0"
            print(f"PASS: generated CLI and web health {health}", flush=True)
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
            log.seek(0)
            print(log.read(), flush=True)
    print(f"PASS: source {source_commit}; generated project {target}", flush=True)
