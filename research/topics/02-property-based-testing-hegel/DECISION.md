# DECISION — Property-Based Testing Scope & Hegel Evaluation

- **Date:** 2026-12-06
- **Leaf (durable reference):** `../../reference/property-based-testing-hegel-2026-12-06.md`
- **ADR:** `../../../docs/adr/0021-property-based-testing-scope-and-hegel-evaluation.md`

## The choice (actionable)

**Keep `hypothesis` + `schemathesis` in `py-launch-blueprint` (and keep
`fast-check` in TypeScript and `proptest` in Rust). Expand Hypothesis +
Schemathesis coverage onto high-ROI pure, rendering, stateful, and contract
seams with zero new dependencies, and defer Hegel (`hegeltest`) until it
reaches `1.0.0` or unlocks a concrete capability we need.**

Confidence: **high** (all package versions, dependency graphs, wheel matrices,
and upstream compatibility docs verified live on 2026-12-06).

## Why-nots (rejected framings)

- *"Swap Hypothesis for `hegeltest` `0.5.4` now for cross-language uniformity"*
  — `schemathesis` (`4.35.0`) depends on `hypothesis<7,>=6.130.12`, so swapping
  still pulls Hypothesis into `uv.lock` (two PBT engines instead of one). Hegel
  is also **Beta** (`0.N.0` breaking minor releases; PyPI classifier
  `3 - Alpha`), ships no Intel macOS wheel, and its own docs recommend keeping
  Hypothesis for existing CI suites unless targeting Antithesis.
- *"Adopt Hegel in TypeScript or Rust first"* — `@hegeldev/hegel` (`0.6.3`,
  `koffi` native FFI, no `darwin-x64`) is far less mature than pure-JS
  `fast-check` (`4.11.0`, ~315M/mo downloads), and Rust `hegeltest` (`0.54.3`,
  117 reverse deps, experimental Windows, heavy at `opt-level = 0`) is not
  ready to replace `proptest` (`1.11.0` / `1.12.0`, 14,694 reverse deps).
- *"Keep PBT limited to the two original round-trip tests"* — leaves high-ROI
  pure and stateful seams (XDG/Windows paths, config secret/layer invariants,
  CLI renderer escaping, `IdempotencyMiddleware` LRU/TTL state machine, and
  RFC 9457 Problem Details contract conformance) guarded only by examples.

## Re-evaluation triggers

1. Hegel reaches stable `1.0.0` with semver guarantees and full platform
   coverage.
2. `schemathesis` supports Hegel (or is replaced), removing transitive
   Hypothesis lock-in.
3. The blueprint adopts Antithesis workloads or multi-threaded concurrent
   stateful testing (`max_concurrency > 1`, `tc.clone()`).
