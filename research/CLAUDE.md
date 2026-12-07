# Research tree — index

Durable, reusable research. Check here BEFORE re-researching a question.

## Current leaves (`reference/`)

- **[python-typing-ty-2026-07-18.md](reference/python-typing-ty-2026-07-18.md)**
  — Python typing best practices grounded in `ty` (Astral). ty is rule-based
  (no strict mode); its correctness core already errors; add `ruff ANN` for the
  annotation-presence gap ty can't check. Includes a verified `[tool.ty.rules]`
  strict-but-practical block, the overly-general→precise replacement table, and
  a file-by-file audit rubric. Tooling: ty 0.0.39, Python floor 3.12.
  Status: **current** (verified 2026-07-18).

- **[property-based-testing-hegel-2026-12-06.md](reference/property-based-testing-hegel-2026-12-06.md)**
  — Evaluation of Hegel (`libhegel` v0.53.3 / `hegeltest` 0.5.4) across the
  Python, TypeScript, and Rust Launch Blueprints, plus high-ROI vs. low-ROI
  PBT seam guidance. Verdict: keep `hypothesis` + `schemathesis` (and
  `fast-check` / `proptest`); defer Hegel until `1.0.0` / Schemathesis
  compatibility or Antithesis adoption.
  Status: **current** (verified 2026-12-06).

## Topics (`topics/`)

- `01-python-typing-best-practices/` — prompt, framing, baseline, DECISION.
- `02-property-based-testing-hegel/` — DECISION (ADR 0021).
