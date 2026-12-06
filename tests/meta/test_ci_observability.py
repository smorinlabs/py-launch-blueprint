"""Behavioral guards for Pattern C parallel runner and CI summary generator."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PARALLEL_SCRIPT = ROOT / "scripts" / "ci-run-parallel.sh"
SUMMARY_SCRIPT = ROOT / "scripts" / "ci_step_summary.py"


@pytest.mark.skipif(os.name == "nt", reason="Parallel shell runner runs on POSIX CI")
def test_parallel_runner_groups_passes_and_highlights_failures(tmp_path):
    bash = shutil.which("bash")
    assert bash
    results_dir = tmp_path / "results"
    proc = subprocess.run(  # noqa: S603 — checked-in helper script
        [
            bash,
            str(PARALLEL_SCRIPT),
            str(results_dir),
            "--",
            "ok-check|just ok|echo 'hello ok'",
            "bad-check|just bad|echo 'boom error: 100% failed' >&2; exit 7",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 1
    assert "::group::PASS ok-check (" in proc.stdout
    assert "::endgroup::" in proc.stdout
    assert "==================== FAIL: bad-check (exit 7," in proc.stdout
    assert "Local repro: just bad" in proc.stdout
    assert "::error title=bad-check failed::" in proc.stdout
    assert "100%25 failed" in proc.stdout
    tsvs = sorted(results_dir.glob("*.tsv"))
    assert len(tsvs) == 2


def test_step_summary_renders_steps_parallel_and_junit(tmp_path):
    results_dir = tmp_path / "results"
    logs_dir = results_dir / "logs"
    logs_dir.mkdir(parents=True)
    bad_log = logs_dir / "0-taplo.log"
    bad_log.write_text("bad toml line\n", encoding="utf-8")
    (results_dir / "0-taplo.tsv").write_text(
        f"taplo\t1\t420\tjust check-toml\t{bad_log}\n",
        encoding="utf-8",
    )

    junit = tmp_path / "junit.xml"
    junit.write_text(
        '<?xml version="1.0" encoding="utf-8"?>'
        "<testsuite tests='2' failures='1'>"
        "<testcase classname='tests.core.test_a' name='test_ok'/>"
        "<testcase classname='tests.core.test_a' name='test_bad'>"
        "<failure message='assert 1 == 2'>AssertionError: 1 != 2</failure>"
        "</testcase>"
        "</testsuite>",
        encoding="utf-8",
    )

    summary = tmp_path / "summary.md"
    env = {
        **os.environ,
        "GITHUB_STEP_SUMMARY": str(summary),
        "STEPS_JSON": json.dumps(
            {
                "ruff_check": {"outcome": "success"},
                "sphinx": {"outcome": "skipped"},
            }
        ),
        "RESULTS_DIR": str(results_dir),
        "STEP_MAP": (
            "ruff_check|Ruff check|just lint|\n"
            "sphinx|Sphinx docs|just docs|no docs changes\n"
        ),
    }
    proc = subprocess.run(  # noqa: S603 — checked-in helper script
        [
            sys.executable,
            str(SUMMARY_SCRIPT),
            "--job",
            "static",
            "--junit",
            str(junit),
            "--emit-junit-annotations",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert "::error title=Test failed%3A tests.core.test_a%3A%3Atest_bad::" in (
        proc.stdout
    )
    rendered = summary.read_text(encoding="utf-8")
    assert "### `static` — ❌ 2 failed" in rendered
    assert "| Ruff check | ✅ pass | — | `just lint` |" in rendered
    assert "| Sphinx docs | ⏭️ skip (no docs changes) | — | `just docs` |" in rendered
    assert "| taplo | ❌ fail (exit 1) | 0.4s | `just check-toml` |" in rendered
    assert "<summary><b>❌ taplo</b>" in rendered
    assert "<summary><b>❌ tests.core.test_a::test_bad</b>" in rendered
