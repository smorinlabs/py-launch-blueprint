"""The bootstrap-acceptance workflow must be safe to use as a required check."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tomllib

import pytest
import yaml

from tests.bootstrap.test_template_press import NAME_SETS, ROOT

WORKFLOW = yaml.safe_load(
    (ROOT / ".github/workflows/bootstrap-acceptance.yml").read_text(encoding="utf-8")
)
posix_only = pytest.mark.skipif(
    sys.platform == "win32", reason="the steps run on Linux; Windows may lack bash"
)


def _script(job: str, step_id: str) -> str:
    return next(
        step["run"]
        for step in WORKFLOW["jobs"][job]["steps"]
        if step.get("id") == step_id
    )


def _bash(script, cwd, **env):
    return subprocess.run(  # noqa: S603 — script from this repository's workflow
        ["bash", "-c", script],  # noqa: S607
        cwd=cwd,
        env={"PATH": os.environ["PATH"], **env},
        capture_output=True,
        text=True,
        check=False,
    )


def test_workflow_always_starts_on_pull_requests_and_in_the_merge_queue():
    triggers = WORKFLOW[True]  # YAML 1.1 reads the key `on` as a boolean.
    assert {"pull_request", "merge_group", "schedule"} <= set(triggers)
    assert not {"paths", "paths-ignore"} & set(triggers["pull_request"] or {})


def test_workflow_runs_every_name_set():
    matrix = WORKFLOW["jobs"]["press"]["strategy"]["matrix"]
    assert matrix["name-set"] == list(NAME_SETS)


def test_one_job_always_reports_the_result():
    gate = WORKFLOW["jobs"]["bootstrap-acceptance"]
    assert gate["name"] == "bootstrap-acceptance"
    assert gate["if"] == "always()"
    assert gate["needs"] == ["plan", "press"]


@posix_only
@pytest.mark.parametrize(
    ("plan", "run", "press", "passes"),
    [
        ("success", "true", "success", True),
        ("success", "false", "skipped", True),
        ("success", "true", "failure", False),
        ("success", "true", "cancelled", False),
        ("success", "true", "skipped", False),
        ("failure", "", "skipped", False),
        ("cancelled", "", "skipped", False),
        ("success", "", "skipped", False),
    ],
)
def test_result_passes_only_when_the_press_ran_or_was_not_needed(
    tmp_path, plan, run, press, passes
):
    result = _bash(
        _script("bootstrap-acceptance", "gate"),
        tmp_path,
        GITHUB_STEP_SUMMARY=os.devnull,
        PLAN_RESULT=plan,
        RUN=run,
        PRESS_RESULT=press,
    )
    assert (result.returncode == 0) is passes, result.stdout + result.stderr


def _edit(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("new\n", encoding="utf-8")


@posix_only
@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda repo: _edit(repo / "projects/a.md"), "false"),
        (lambda repo: _edit(repo / "docs/research/b.md"), "false"),
        (lambda _repo: None, "true"),
        (lambda repo: _edit(repo / "README.md"), "true"),
        (
            lambda repo: (_edit(repo / "projects/a.md"), _edit(repo / "docs/c.md")),
            "true",
        ),
        # Both make press refuse: a stale [[remove]] rule, and a link there.
        (lambda repo: (repo / "projects/a.md").unlink(), "true"),
        (lambda repo: (repo / "projects/link").symlink_to("a.md"), "true"),
        (lambda repo: _edit(repo / "projects-x/a.md"), "true"),
    ],
    ids=[
        "edit in a removed folder",
        "addition to a removed folder",
        "no change",
        "edit elsewhere",
        "both",
        "deletion in a removed folder",
        "symlink in a removed folder",
        "folder with a similar name",
    ],
)
def test_press_is_skipped_only_when_no_change_can_affect_it(tmp_path, change, expected):
    def git(*args):
        return subprocess.run(  # noqa: S603 — fixed local git commands
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],  # noqa: S607
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    git("init", "-q")
    for name in ("projects/a.md", "README.md"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text("old\n", encoding="utf-8")
    git("add", "--all")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD")
    change(tmp_path)
    git("add", "--all")
    git("commit", "-q", "--allow-empty", "-m", "change")

    def plan(event, base_sha):
        output = tmp_path / ".git/github-output"
        output.write_text("", encoding="utf-8")
        result = _bash(
            _script("plan", "decide"),
            tmp_path,
            GITHUB_OUTPUT=str(output),
            EVENT_NAME=event,
            BASE_SHA=base_sha,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return output.read_text(encoding="utf-8").strip()

    assert plan("pull_request", base) == f"run={expected}"
    for event, base_sha in (
        ("pull_request", ""),
        ("pull_request", "f" * 40),
        ("merge_group", base),
        ("schedule", ""),
    ):
        assert plan(event, base_sha) == "run=true"


def test_press_is_skipped_only_for_folders_that_the_press_removes():
    match = re.search(r"^removed='([^']+)'$", _script("plan", "decide"), re.M)
    assert match
    rules = tomllib.loads((ROOT / "press/press-rules.toml").read_text(encoding="utf-8"))
    declared = {rule["dir"] for rule in rules["remove"] if "dir" in rule}
    assert set(match[1].split("|")) <= declared
