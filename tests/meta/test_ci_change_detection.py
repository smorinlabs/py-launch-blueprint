"""The CI `changes` detector decides which jobs and surfaces a run executes."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = "owner/repo"
RELEASE_BRANCH = "release-please--branches--main--components--pkg"

BASE_FILES = {
    ".release-please-manifest.json": '{\n  ".": "1.0.0"\n}\n',
    "CHANGELOG.md": "# Changelog\n",
    "pyproject.toml": (
        '[project]\nname = "pkg"\nversion = "1.0.0"\ndependencies = ["click>=8"]\n'
    ),
    "uv.lock": (
        '[[package]]\nname = "click"\nversion = "8.0.0"\n\n'
        '[[package]]\nname = "pkg"\nversion = "1.0.0"\n'
        'source = { editable = "." }\n'
    ),
    "src/pkg/__init__.py": "",
    "src/pkg/core/models.py": "X = 1\n",
    "src/pkg/cli/main.py": "CLI = 1\n",
    "src/pkg/web/app.py": "WEB = 1\n",
    "src/pkg/logging.py": "LOG = 1\n",
    "docs/index.md": "# Docs\n",
    "scripts/release_commits.cjs": "module.exports = {};\n",
}

RELEASE_BUMP = {
    ".release-please-manifest.json": '{\n  ".": "1.1.0"\n}\n',
    "CHANGELOG.md": "# Changelog\n\n## 1.1.0\n\n- feat: thing\n",
    "pyproject.toml": BASE_FILES["pyproject.toml"].replace("1.0.0", "1.1.0"),
    "uv.lock": BASE_FILES["uv.lock"].replace('version = "1.0.0"', 'version = "1.1.0"'),
}

SURFACE_KEYS = (
    "code",
    "core",
    "cli",
    "web",
    "logging",
    "meta",
    "container",
    "packaging",
    "removable",
    "docs",
    "workflows",
    "yaml",
    "openapi",
    "release",
    "release_tooling",
    "ci_full",
)


def _detect_script() -> str:
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    steps = workflow["jobs"]["changes"]["steps"]
    (detect,) = [step for step in steps if step.get("id") == "detect"]
    return detect["run"]


def _git(repo: Path, *args: str) -> str:
    git = shutil.which("git")
    assert git
    return subprocess.run(  # noqa: S603 — fixed git arguments in a temp repo
        [git, "-c", "commit.gpgsign=false", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _write(repo: Path, files: dict[str, str]) -> None:
    for name, content in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)


def _run(
    tmp_path: Path,
    change: dict[str, str],
    *,
    event: str = "pull_request",
    head_ref: str = "feature",
    head_repo: str = REPOSITORY,
    has_ci_full: str = "false",
    ci_pr_mode: str = "",
    ci_pr_os_matrix: str = "",
    base_sha_override: str | None = None,
) -> dict[str, str]:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "ci@example.invalid")
    _git(repo, "config", "user.name", "ci")
    _write(repo, BASE_FILES)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    base = _git(repo, "rev-parse", "HEAD")
    _write(repo, change)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "change")

    output = tmp_path / "output"
    output.touch()
    bash = shutil.which("bash")
    assert bash
    env = {
        **os.environ,
        "GITHUB_OUTPUT": str(output),
        "EVENT_NAME": event,
        "BASE_SHA": base if base_sha_override is None else base_sha_override,
        "HEAD_REF": head_ref if event == "pull_request" else "",
        "HEAD_REPO": head_repo if event == "pull_request" else "",
        "REPOSITORY": REPOSITORY,
        "HAS_CI_FULL": has_ci_full,
        "CI_PR_MODE": ci_pr_mode,
        "CI_PR_OS_MATRIX": ci_pr_os_matrix,
    }
    result = subprocess.run(  # noqa: S603 — checked-in script, synthetic repo
        [bash, "-c", _detect_script()],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    pairs = (line.split("=", 1) for line in output.read_text().splitlines())
    return dict(pairs)


def _surfaces(outputs: dict[str, str]) -> dict[str, str]:
    return {k: outputs[k] for k in SURFACE_KEYS}


def _matrix_cells(outputs: dict[str, str]) -> list[dict[str, str]]:
    return json.loads(outputs["test_matrix"])["include"]


pytestmark = pytest.mark.skipif(os.name == "nt", reason="CI detector runs on Ubuntu")


def test_push_without_base_sha_fails_closed_to_everything(tmp_path):
    outputs = _run(
        tmp_path,
        {"docs/index.md": "# New\n"},
        event="push",
        base_sha_override="",
    )
    assert outputs["code"] == "true"
    assert outputs["ci_full"] == "true"
    assert outputs["release_tooling"] == "true"
    assert len(_matrix_cells(outputs)) == 4


def test_push_and_merge_group_fast_path_strict_docs_only(tmp_path):
    for event in ("push", "merge_group"):
        sub = tmp_path / event
        sub.mkdir()
        outputs = _run(sub, {"docs/index.md": "# New\n"}, event=event)
        assert outputs["code"] == "false"
        assert outputs["docs"] == "true"
        assert outputs["container"] == "false"
        assert outputs["ci_full"] == "false"


def test_push_and_merge_group_code_change_runs_full_matrix(tmp_path):
    for event in ("push", "merge_group"):
        sub = tmp_path / event
        sub.mkdir()
        outputs = _run(sub, {"src/pkg/cli/main.py": "CLI = 2\n"}, event=event)
        assert outputs["code"] == "true"
        assert outputs["ci_full"] == "true"
        assert outputs["container"] == "true"
        assert len(_matrix_cells(outputs)) == 4


def test_docs_only_pull_request_skips_heavy_jobs(tmp_path):
    outputs = _run(tmp_path, {"docs/index.md": "# New\n"})
    assert outputs["code"] == "false"
    assert outputs["meta"] == "false"
    assert outputs["container"] == "false"
    assert outputs["packaging"] == "false"
    assert outputs["removable"] == "false"
    assert outputs["release"] == "false"
    assert outputs["release_tooling"] == "false"
    assert outputs["docs"] == "true"


def test_cli_only_pr_scopes_surfaces_and_skips_container(tmp_path):
    outputs = _run(tmp_path, {"src/pkg/cli/main.py": "CLI = 2\n"})
    assert outputs["code"] == "true"
    assert outputs["cli"] == "true"
    assert outputs["web"] == "false"
    assert outputs["core"] == "false"
    assert outputs["container"] == "false"
    assert outputs["packaging"] == "true"
    assert outputs["removable"] == "true"
    assert len(_matrix_cells(outputs)) == 4


def test_web_only_pr_triggers_web_and_container(tmp_path):
    outputs = _run(tmp_path, {"src/pkg/web/app.py": "WEB = 2\n"})
    assert outputs["code"] == "true"
    assert outputs["web"] == "true"
    assert outputs["cli"] == "false"
    assert outputs["container"] == "true"
    assert outputs["packaging"] == "true"
    assert outputs["removable"] == "true"


def test_dockerfile_only_pr_runs_container_and_meta_on_linux_only(tmp_path):
    outputs = _run(tmp_path, {"Dockerfile": "FROM python:3.13-slim\n"})
    assert outputs["code"] == "false"
    assert outputs["container"] == "true"
    assert outputs["meta"] == "true"
    assert outputs["packaging"] == "false"
    assert outputs["removable"] == "false"
    assert _matrix_cells(outputs) == [{"os": "ubuntu", "python-version": "3.13"}]


def test_workflow_only_pr_runs_meta_on_linux_only(tmp_path):
    outputs = _run(tmp_path, {".github/workflows/secret-scan.yml": "name: s\n"})
    assert outputs["code"] == "false"
    assert outputs["meta"] == "true"
    assert outputs["workflows"] == "true"
    assert outputs["yaml"] == "true"
    assert outputs["container"] == "false"
    assert _matrix_cells(outputs) == [{"os": "ubuntu", "python-version": "3.13"}]


def test_openapi_change_sets_openapi_web_and_container(tmp_path):
    outputs = _run(tmp_path, {"docs/api/openapi.json": "{}\n"})
    assert outputs["openapi"] == "true"
    assert outputs["web"] == "true"
    assert outputs["container"] == "true"
    assert outputs["code"] == "true"


def test_readme_triggers_packaging_and_container_without_os_matrix(tmp_path):
    outputs = _run(tmp_path, {"README.md": "# Updated\n"})
    assert outputs["code"] == "false"
    assert outputs["packaging"] == "true"
    assert outputs["removable"] == "true"
    assert outputs["container"] == "true"
    assert outputs["docs"] == "true"


def test_unknown_file_fails_closed_across_all_surfaces(tmp_path):
    outputs = _run(tmp_path, {"brand_new_config.xyz": "1\n"})
    for key in (
        "code",
        "core",
        "cli",
        "web",
        "logging",
        "meta",
        "container",
        "packaging",
        "removable",
    ):
        assert outputs[key] == "true", key


def test_ci_full_label_and_repo_var_force_full_matrix(tmp_path):
    by_label = _run(
        tmp_path / "label",
        {"docs/index.md": "# New\n"},
        has_ci_full="true",
        ci_pr_os_matrix="linux-only",
    )
    assert by_label["ci_full"] == "true"
    assert by_label["code"] == "true"
    assert len(_matrix_cells(by_label)) == 4

    by_var = _run(
        tmp_path / "var",
        {"docs/index.md": "# New\n"},
        ci_pr_mode="full",
        ci_pr_os_matrix="linux-only",
    )
    assert by_var["ci_full"] == "true"
    assert len(_matrix_cells(by_var)) == 4


def test_linux_only_os_matrix_escape_hatch_on_code_pr(tmp_path):
    outputs = _run(
        tmp_path,
        {"src/pkg/cli/main.py": "CLI = 2\n"},
        ci_pr_os_matrix="linux-only",
    )
    assert outputs["code"] == "true"
    assert _matrix_cells(outputs) == [{"os": "ubuntu", "python-version": "3.13"}]


def test_code_pull_request_skips_release_generation(tmp_path):
    outputs = _run(tmp_path, {"src/pkg/__init__.py": "X = 1\n"})
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"
    assert outputs["release_tooling"] == "false"


@pytest.mark.parametrize(
    "path",
    [
        "scripts/release_commits.cjs",
        "scripts/release_please.cjs",
        "scripts/release-notes.cjs",
        "scripts/run-release-tests.sh",
        "tests/release/new.test.js",
        "package.json",
        "bun.lock",
        ".bun-version",
        "release-please-config.json",
        ".github/workflows/ci.yml",
    ],
)
def test_release_tooling_change_runs_release_generation(tmp_path, path):
    outputs = _run(tmp_path, {path: "changed\n"})
    assert outputs["release"] == "false"
    assert outputs["release_tooling"] == "true"
    assert outputs["meta"] == "true"


def test_release_please_version_bump_takes_the_fast_path(tmp_path):
    outputs = _run(tmp_path, RELEASE_BUMP, head_ref=RELEASE_BRANCH)
    assert outputs["code"] == "false"
    assert outputs["release"] == "true"
    assert outputs["packaging"] == "true"
    assert outputs["release_tooling"] == "false"


def test_release_named_branch_touching_source_runs_everything(tmp_path):
    change = {**RELEASE_BUMP, "src/pkg/__init__.py": "X = 1\n"}
    outputs = _run(tmp_path, change, head_ref=RELEASE_BRANCH)
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"


def test_release_named_branch_with_dependency_change_runs_everything(tmp_path):
    pyproject = RELEASE_BUMP["pyproject.toml"].replace("click>=8", "click>=9")
    change = {**RELEASE_BUMP, "pyproject.toml": pyproject}
    outputs = _run(tmp_path, change, head_ref=RELEASE_BRANCH)
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"


def test_release_named_branch_with_lock_dependency_bump_runs_everything(tmp_path):
    lock = RELEASE_BUMP["uv.lock"].replace('version = "8.0.0"', 'version = "8.1.0"')
    change = {**RELEASE_BUMP, "uv.lock": lock}
    outputs = _run(tmp_path, change, head_ref=RELEASE_BRANCH)
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"


def test_large_non_version_edit_on_release_branch_runs_everything(tmp_path):
    noise = "".join(f"# filler line {i}\n" for i in range(20000))
    pyproject = RELEASE_BUMP["pyproject.toml"] + noise
    change = {**RELEASE_BUMP, "pyproject.toml": pyproject}
    outputs = _run(tmp_path, change, head_ref=RELEASE_BRANCH)
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"


def test_large_code_diff_is_not_docs_only(tmp_path):
    change = {f"src/pkg/mod_{i}.py": "X = 1\n" for i in range(3000)}
    change["docs/index.md"] = "# New\n"
    outputs = _run(tmp_path, change)
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"


def test_release_branch_with_extra_manifest_change_runs_everything(tmp_path):
    manifest = '{\n  ".": "1.1.0",\n  "extra": "1.0.0"\n}\n'
    change = {**RELEASE_BUMP, ".release-please-manifest.json": manifest}
    outputs = _run(tmp_path, change, head_ref=RELEASE_BRANCH)
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"


def test_release_bump_from_a_fork_runs_everything(tmp_path):
    outputs = _run(
        tmp_path, RELEASE_BUMP, head_ref=RELEASE_BRANCH, head_repo="fork/repo"
    )
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"


def test_release_bump_on_an_ordinary_branch_runs_everything(tmp_path):
    outputs = _run(tmp_path, RELEASE_BUMP, head_ref="feature/bump")
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"


def test_release_named_branch_without_version_change_runs_everything(tmp_path):
    change = {"pyproject.toml": BASE_FILES["pyproject.toml"] + "# note\n"}
    outputs = _run(tmp_path, change, head_ref=RELEASE_BRANCH)
    assert outputs["code"] == "true"
    assert outputs["release"] == "false"


# --- workflow shape ---------------------------------------------------------

WORKFLOWS = ROOT / ".github" / "workflows"
PR_ONLY_CANCEL = "${{ github.event_name == 'pull_request' }}"

# The press [[remove]]s these from generated projects (press/press-rules.toml).
TEMPLATE_ONLY = {"bootstrap-acceptance.yml", "template-receipt-guard.yml"}


def _workflow(name: str) -> dict:
    path = WORKFLOWS / name
    if name in TEMPLATE_ONLY and not path.exists():
        assert (ROOT / "press" / "press-receipt.toml").exists(), name
        pytest.skip(f"{name} is template-only")
    return yaml.safe_load(path.read_text())


def test_ci_ok_needs_every_other_job():
    jobs = _workflow("ci.yml")["jobs"]
    assert set(jobs["ci-ok"]["needs"]) == set(jobs) - {"ci-ok"}


def test_heavy_jobs_follow_surface_outputs():
    jobs = _workflow("ci.yml")["jobs"]
    assert "needs.changes.outputs.code == 'true'" in jobs["test"]["if"]
    assert "needs.changes.outputs.meta == 'true'" in jobs["test"]["if"]
    assert "needs.changes.outputs.packaging == 'true'" in jobs["build-smoke"]["if"]
    assert "needs.changes.outputs.removable == 'true'" in jobs["build-smoke"]["if"]
    assert "needs.changes.outputs.release == 'true'" in jobs["build-smoke"]["if"]
    assert jobs["container-check"]["if"] == "needs.changes.outputs.container == 'true'"


def test_static_job_reports_every_tool_without_short_circuit():
    steps = _workflow("ci.yml")["jobs"]["static"]["steps"]
    by_id = {step.get("id"): step for step in steps if step.get("id")}
    required_ids = (
        "ruff_check",
        "ty_full",
        "bandit",
        "import_linter",
        "tach_check",
        "tach_external",
        "api_compat",
        "actionlint",
        "yamllint",
        "sphinx",
        "hygiene_parallel",
    )
    for sid in required_ids:
        assert sid in by_id, sid
        cond = by_id[sid]["if"]
        assert "!cancelled()" in cond, sid
        assert "steps.setup.outcome == 'success'" in cond, sid
        assert not by_id[sid].get("continue-on-error", False), sid
    for sid in (
        "commitlint_humans",
        "commitlint_dependabot",
        "commitlint_push",
        "oasdiff",
    ):
        assert sid in by_id, sid
        assert "!cancelled()" in by_id[sid]["if"], sid
        assert not by_id[sid].get("continue-on-error", False), sid


def test_pushes_lint_commits_by_author():
    steps = _workflow("ci.yml")["jobs"]["static"]["steps"]
    by_id = {step.get("id"): step for step in steps if step.get("id")}
    assert "github.event_name == 'pull_request'" in by_id["commitlint_humans"]["if"]
    push = by_id["commitlint_push"]
    assert "github.event_name == 'push'" in push["if"]
    assert "scripts/lint-pushed-commits.sh" in push["run"]
    assert push["env"]["BASE_SHA"] == "${{ github.event.before }}"


@pytest.mark.parametrize(
    ("workflow", "job"),
    [
        ("press-verify.yml", None),
        ("template-receipt-guard.yml", None),
        ("claude-code-review.yml", None),
        ("dependency-review.yml", None),
        ("ci.yml", None),
        ("codeql.yml", None),
        ("secret-scan.yml", None),
        ("bootstrap-acceptance.yml", None),
    ],
)
def test_pull_request_runs_cancel_without_cancelling_main(workflow, job):
    data = _workflow(workflow)
    owner = data["jobs"][job] if job else data
    concurrency = owner["concurrency"]
    assert "github.event.pull_request.number || github.sha" in concurrency["group"]
    assert concurrency["cancel-in-progress"] == PR_ONLY_CANCEL
