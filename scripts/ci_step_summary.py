#!/usr/bin/env python3
"""Render unified Pattern C Markdown scoreboards for GitHub Actions summaries.

Supports two modes:
- ``job`` (default): combines Pattern A step outcomes (``STEPS_JSON`` +
  ``STEP_MAP``), optional Pattern B parallel-phase records (``RESULTS_DIR``),
  and optional JUnit XML reports (``--junit``) into a single concise GFM table
  plus capped ``<details>`` failure tails under ``$GITHUB_STEP_SUMMARY``.
- ``ci-ok``: renders a top-level workflow scoreboard from ``NEEDS_JSON`` and
  optional ``PLAN_JSON`` showing which surfaces triggered and why jobs ran or
  were skipped.

Uses Python standard library only so it runs on any runner without extra deps.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

MAX_CHECK_BYTES = 16_384
MAX_TOTAL_BYTES = 262_144
MAX_JUNIT_ANNOTATIONS = 10

STATUS_ICONS = {
    "success": "✅ pass",
    "failure": "❌ fail",
    "skipped": "⏭️ skip",
    "cancelled": "🚫 cancel",
}


def _escape_data(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _escape_prop(value: str) -> str:
    return _escape_data(value).replace(":", "%3A").replace(",", "%2C")


def _parse_junit(
    paths: list[Path],
) -> tuple[int, int, int, list[tuple[str, str, str]]]:
    """Return (total, failures_and_errors, skipped, failed_cases)."""
    total = 0
    failed = 0
    skipped = 0
    cases: list[tuple[str, str, str]] = []
    for junit_path in paths:
        if not junit_path.is_file():
            continue
        # Local runner-generated JUnit XML; never parses untrusted network XML.
        root = ET.parse(junit_path).getroot()  # noqa: S314
        for tc in root.iter("testcase"):
            total += 1
            if tc.find("skipped") is not None:
                skipped += 1
                continue
            issue = tc.find("failure")
            if issue is None:
                issue = tc.find("error")
            if issue is not None:
                failed += 1
                classname = tc.attrib.get("classname", "")
                name = tc.attrib.get("name", "unknown")
                fqn = f"{classname}::{name}" if classname else name
                message = issue.attrib.get("message", "").strip()
                detail = (issue.text or "").strip()
                cases.append((fqn, message, detail))
    return total, failed, skipped, cases


def _render_job_summary(
    job_label: str,
    steps: dict[str, dict[str, object]],
    step_map: str,
    results_dir: Path | None,
    junit_paths: list[Path],
    *,
    emit_junit_annotations: bool,
) -> str:
    rows: list[tuple[str, str, str, str]] = []
    failed_logs: list[tuple[str, str, str]] = []

    for raw_line in step_map.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split("|")
        if len(parts) < 3:
            continue
        sid, label, repro = parts[0], parts[1], parts[2]
        skip_reason = parts[3] if len(parts) >= 4 else ""
        step_info = steps.get(sid, {})
        outcome = str(step_info.get("outcome", "skipped"))
        status = STATUS_ICONS.get(outcome, outcome)
        if outcome == "skipped" and skip_reason:
            status = f"⏭️ skip ({skip_reason})"
        rows.append((label, status, "—", f"`{repro}`"))

    if results_dir is not None and results_dir.is_dir():
        for meta in sorted(results_dir.glob("*.tsv")):
            parts = meta.read_text(encoding="utf-8").rstrip("\n").split("\t", 4)
            if len(parts) != 5:
                continue
            name, rc, dur_ms, repro, log_path = parts
            status = "✅ pass" if rc == "0" else f"❌ fail (exit {rc})"
            dur = f"{int(dur_ms) / 1000:.1f}s"
            rows.append((name, status, dur, f"`{repro}`"))
            if rc != "0":
                log_file = Path(log_path)
                if log_file.is_file():
                    tail = "\n".join(
                        log_file.read_text(
                            encoding="utf-8", errors="replace"
                        ).splitlines()[-60:]
                    )
                    failed_logs.append((name, repro, tail))

    existing_junits = [p for p in junit_paths if p.is_file()]
    junit_total, junit_failed, junit_skipped, junit_cases = _parse_junit(
        existing_junits
    )
    if existing_junits:
        passed = max(junit_total - junit_failed - junit_skipped, 0)
        summary_str = f"{passed} passed, {junit_failed} failed, {junit_skipped} skipped"
        status = "❌ fail" if junit_failed else "✅ pass"
        rows.append((f"Test results ({summary_str})", status, "—", "`just test`"))
        for idx, (fqn, message, detail) in enumerate(junit_cases):
            body = "\n".join(part for part in (message, detail) if part)
            failed_logs.append((fqn, "just test", body))
            if emit_junit_annotations and idx < MAX_JUNIT_ANNOTATIONS:
                headline = message or f"{fqn} failed"
                title = _escape_prop(f"Test failed: {fqn}")
                data = _escape_data(headline[:400])
                print(f"::error title={title}::{data}")

    n_fail = sum(1 for _, st, _, _ in rows if "❌" in st)
    badge = f"❌ {n_fail} failed" if n_fail else "✅ all passed"
    lines = [
        f"### `{job_label}` — {badge}",
        "",
        "| Check | Status | Duration | Local repro |",
        "| :--- | :--- | ---: | :--- |",
    ]
    for label, status, dur, repro in rows:
        lines.append(f"| {label} | {status} | {dur} | {repro} |")

    total_bytes = 0
    for name, repro, text in failed_logs:
        excerpt = text[:MAX_CHECK_BYTES]
        if total_bytes + len(excerpt) > MAX_TOTAL_BYTES:
            lines.append(
                "\n> Additional failure logs omitted to stay within "
                "`$GITHUB_STEP_SUMMARY` limits."
            )
            break
        total_bytes += len(excerpt)
        lines.extend(
            [
                "",
                "<details>",
                f"<summary><b>❌ {name}</b> — repro: <code>{repro}</code></summary>",
                "",
                "```text",
                excerpt,
                "```",
                "</details>",
            ]
        )

    return "\n".join(lines) + "\n"


def _render_ci_ok_summary(
    needs: dict[str, dict[str, object]],
    plan: dict[str, str],
) -> str:
    failed = [
        name
        for name, info in needs.items()
        if str(info.get("result", "")) not in {"success", "skipped"}
    ]
    badge = f"❌ {len(failed)} failed" if failed else "✅ passed"
    lines = [f"### CI Summary (`ci-ok`) — {badge}", ""]

    active = sorted(k for k, v in plan.items() if v == "true")
    if active:
        chips = ", ".join(f"`{k}`" for k in active)
        lines.append(f"**Active surfaces:** {chips}")
    elif plan:
        lines.append("**Active surfaces:** none (docs-only fast path)")
    lines.extend(["", "| Job | Result |", "| :--- | :--- |"])

    for name, info in needs.items():
        res = str(info.get("result", "unknown"))
        icon = STATUS_ICONS.get(res, f"❌ {res}")
        lines.append(f"| `{name}` | {icon} |")

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write GitHub Actions step summary.")
    parser.add_argument(
        "--mode",
        choices=("job", "ci-ok"),
        default="job",
        help="Summary mode to render.",
    )
    parser.add_argument("--job", default=os.environ.get("JOB_LABEL", "CI"))
    parser.add_argument(
        "--junit",
        action="append",
        default=[],
        help="Path to JUnit XML report (may be repeated).",
    )
    parser.add_argument(
        "--emit-junit-annotations",
        action="store_true",
        help="Emit up to 10 ::error:: annotations for JUnit failures.",
    )
    args = parser.parse_args(argv)

    if args.mode == "ci-ok":
        needs = json.loads(os.environ.get("NEEDS_JSON", "{}"))
        plan = json.loads(os.environ.get("PLAN_JSON", "{}"))
        rendered = _render_ci_ok_summary(needs, plan)
    else:
        steps = json.loads(os.environ.get("STEPS_JSON", "{}"))
        step_map = os.environ.get("STEP_MAP", "")
        raw_dir = os.environ.get("RESULTS_DIR", "")
        results_dir = Path(raw_dir) if raw_dir else None
        rendered = _render_job_summary(
            args.job,
            steps,
            step_map,
            results_dir,
            [Path(p) for p in args.junit],
            emit_junit_annotations=args.emit_junit_annotations,
        )

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with Path(summary_path).open("a", encoding="utf-8") as fh:
            fh.write(rendered)
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
