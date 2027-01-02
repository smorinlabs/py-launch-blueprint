"""Pushes to `main` lint each commit with the config that fits its author."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "lint-pushed-commits.sh"
HUMAN = ("Dev Example", "dev@example.com")
DEPENDABOT = ("dependabot[bot]", "49699333+dependabot[bot]@users.noreply.github.com")
STRICT = "commitlint.config.mjs"
RELAXED = "commitlint.dependabot.config.mjs"

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="needs bash")

# Stands in for `bun <cli.js> --config <file>`: logs the config and the subject,
# and rejects any message that contains "bad".
FAKE_BUN = """#!/usr/bin/env bash
message="$(cat)"
echo "$3 ${message%%$'\\n'*}" >> "$LINT_LOG"
[[ "$message" != *bad* ]]
"""


class Repo:
    def __init__(self, tmp_path: Path) -> None:
        self.path = tmp_path / "repo"
        self.log = tmp_path / "lint.log"
        self.bin = tmp_path / "bin"
        self.path.mkdir()
        self.bin.mkdir()
        bun = self.bin / "bun"
        bun.write_text(FAKE_BUN)
        bun.chmod(0o755)
        self.git("init", "-q", "-b", "main")
        self.base = self.commit("chore: base", HUMAN)

    def git(self, *args: str, author: tuple[str, str] = HUMAN) -> str:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env |= {
            "GIT_AUTHOR_NAME": author[0],
            "GIT_AUTHOR_EMAIL": author[1],
            "GIT_COMMITTER_NAME": "GitHub",
            "GIT_COMMITTER_EMAIL": "noreply@example.com",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        return subprocess.run(  # noqa: S603 - fixed git calls in a temp repo
            ["git", *args],  # noqa: S607
            cwd=self.path,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def commit(self, message: str, author: tuple[str, str]) -> str:
        self.git("commit", "-q", "--allow-empty", "-m", message, author=author)
        return self.git("rev-parse", "HEAD")

    def lint(self, base: str) -> tuple[int, list[str]]:
        bash = shutil.which("bash")
        assert bash
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env |= {
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "LINT_LOG": str(self.log),
        }
        result = subprocess.run(  # noqa: S603 - the repo's own script
            [bash, str(SCRIPT), base, "HEAD"],
            cwd=self.path,
            env=env,
            check=False,
            capture_output=True,
            text=True,
        )
        lines = self.log.read_text().splitlines() if self.log.exists() else []
        return result.returncode, lines


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


def test_each_commit_gets_the_config_for_its_author(repo: Repo):
    repo.git("checkout", "-q", "-b", "update")
    repo.commit("chore(deps): bump a", DEPENDABOT)
    repo.commit("fix: adapt to a", HUMAN)
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--no-ff", "-m", "Merge pull request #1", "update")
    code, linted = repo.lint(repo.base)
    assert code == 0
    assert linted == [
        f"{RELAXED} chore(deps): bump a",
        f"{STRICT} fix: adapt to a",
    ]


def test_one_bad_commit_fails_after_all_are_linted(repo: Repo):
    repo.commit("bad message", HUMAN)
    repo.commit("fix: good", HUMAN)
    code, linted = repo.lint(repo.base)
    assert code == 1
    assert len(linted) == 2


@pytest.mark.parametrize("base", ["", "0" * 40, "1" * 40])
def test_unknown_base_lints_only_the_newest_commit(repo: Repo, base: str):
    repo.commit("fix: newest", HUMAN)
    assert repo.lint(base) == (0, [f"{STRICT} fix: newest"])


def test_no_new_commits_passes(repo: Repo):
    assert repo.lint(repo.base) == (0, [])
