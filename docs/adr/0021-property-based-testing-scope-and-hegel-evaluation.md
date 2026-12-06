# 0021. Property-based testing scope and Hegel evaluation

- **Status:** Accepted
- **Date:** 2026-12-06
- **Deciders:** Steve Morin
- **Related:** [0019](0019-testing-strategy-and-tooling.md) (initial Hypothesis
  adoption, WL-013), [0002](0002-no-secrets-in-config-file.md),
  [0004](0004-config-errors-degrade-to-warnings.md),
  [0011](0011-windows-native-paths-xdg-overrides.md),
  [0013](0013-web-service-best-practices.md),
  [0020](0020-library-first-core-isolation-and-extras.md),
  `research/reference/property-based-testing-hegel-2026-12-06.md`

## Context

ADR 0019 introduced `hypothesis` (WL-013) alongside `schemathesis` (WEB-50),
but initial property-based testing (PBT) coverage in `py-launch-blueprint` was
limited to two core round-trip tests (`Project` JSON and atomic TOML
write→read) plus a `not_a_server_error` Schemathesis check. Several high-value
invariants — XDG/Windows path resolution, config secret rejection and layered
degradation, CLI renderer escaping across adversarial Unicode/markup/ANSI
inputs, stateful `IdempotencyMiddleware` LRU/TTL behavior, and RFC 9457
Problem Details contract enforcement — relied solely on hand-picked examples.

At the same time, **Hegel** (`https://hegel.dev`, MIT license) — a universal
PBT engine built by the creators of Hypothesis at Antithesis around a shared
Rust core (`libhegel` v0.53.3) with 8 official language frontends released on
2026-12-01 — raised a cross-blueprint tooling question: should
`py-launch-blueprint` (and its sibling TypeScript and Rust blueprints) adopt
Hegel for a shared PBT engine, or deepen coverage on existing ecosystem tools?

Live empirical verification on 2026-12-06 established the following constraints:

- **Maturity & stability:** Hegel is currently **Beta** with `0.N.0` breaking
  minor releases; `hegel.dev/compatibility` advises waiting for `1.0.0` if API
  stability matters. The Python frontend (`hegeltest` `0.5.4`, imported as
  `hegel`; PyPI `hegel` is an unrelated LLM package `0.0.3`) carries the PyPI
  trove classifier `Development Status :: 3 - Alpha`.
- **Packaging & platform matrix:** `hegeltest` ships 25 PyO3/maturin wheels
  bundling `libhegel` (CPython 3.11–3.15 on `manylinux` `x86_64`/`aarch64`,
  `macosx` `arm64`, `win` `amd64`/`arm64`) with **no Intel macOS wheel**.
- **Transitive Hypothesis dependency:** `schemathesis` (`4.35.0` latest;
  `4.32.2` locked) depends on `hypothesis<7,>=6.130.12`. Swapping direct PBT
  tests to `hegeltest` would still pull Hypothesis into `uv.lock`, resulting
  in two PBT engines to maintain.
- **Upstream guidance:** Hegel's own
  `frontends/python/docs/explanation/hypothesis.md` recommends keeping
  Hypothesis for existing CI suites unless targeting Antithesis.
- **Cross-blueprint parity:** In TypeScript, `fast-check` (`4.11.0`, ~315M/mo
  npm downloads, pure JS `pure-rand` with `fc.commands` and `fc.scheduler()`)
  is much more mature than `@hegeldev/hegel` (`0.6.3`, ~1.6M/mo, `koffi` native
  FFI, no `darwin-x64`). In Rust, `proptest` (`1.11.0` pinned / `1.12.0`
  latest, 14,694 reverse deps) remains the standard over `hegeltest` (`0.54.3`,
  117 reverse deps, MSRV 1.86, experimental Windows, compute-heavy at
  `opt-level = 0`).

## Decision

1. **Keep `hypothesis` + `schemathesis` in `py-launch-blueprint` (zero new
   dependencies)** and defer Hegel (`hegeltest`) across the blueprint family
   until re-evaluation triggers are met.
2. **Define an explicit PBT scope boundary** inherited by generated projects:
   - **High-ROI PBT seams** (guard with Hypothesis / Schemathesis):
     - Serialization round-trips (`Project` JSON, atomic TOML write→read).
     - Pure path/environment resolution (`core/paths.py` across POSIX and
       Windows branches: absolute `XDG_*` overrides win, relative/empty values
       fall back, `XDG_CONFIG_DIRS` filters and preserves order).
     - Config secret rejection, key/value coercion, and tolerant layered
       merging (`core/config.py`, `core/settings.py`).
     - CLI output renderers and display formatters (`cli/output.py`,
       `cli/renderers.py`, `cli/format.py`) over adversarial Unicode, pipes,
       quotes, commas, newlines, Rich markup brackets, and ANSI escapes.
     - Stateful middleware/cache models (`web/idempotency.py` via Hypothesis
       `RuleBasedStateMachine` checking replay fidelity, safe-method/error
       bypass, LRU eviction, capacity bound, and TTL expiry against an
       independent reference model).
     - OpenAPI HTTP contract invariants (`tests/web/test_contract.py` via
       Schemathesis `not_a_server_error` plus a custom RFC 9457
       `application/problem+json` check for all non-2xx JSON / error responses).
   - **Low-ROI anti-patterns** (keep on example or snapshot tests):
     - Exact CLI `--help` formatting (Syrupy golden snapshots).
     - Framework wiring, route mounting, and one-off error-table lookups.
     - Tautological properties that re-implement the code under test without an
       independent oracle or algebraic law.
3. **Preserve core-test isolation (ADR 0020):** Core property tests in
   `tests/core/test_properties.py` carry zero CLI or web imports so
   `just test-core` and removable-adapter checks stay green. CLI and web
   property tests live under `tests/cli/test_properties.py` and
   `tests/web/test_idempotency_properties.py`, automatically skipped when their
   optional extras are absent.

## Consequences

- **Immediate defect detection:** Expanding CLI property tests immediately
  uncovered two edge-case bugs in `cli/output.py` and `cli/renderers.py` —
  untrusted bracket tokens such as `"[/]"` raising `rich.errors.MarkupError` in
  plain `TEXT` tables and embedded newlines splitting `MARKDOWN` table rows —
  both fixed alongside the new tests.
- **Zero dependency or build-matrix churn:** No native FFI wheels, no Intel
  macOS gaps, no dual PBT runtime alongside Schemathesis, and no pre-1.0 API
  churn for generated forks.
- **Fast local and CI feedback:** All new core, CLI, and stateful web property
  tests run in a few seconds with `deadline=None` (from the shared `plbp`
  Hypothesis profile in `tests/conftest.py`), while OpenAPI contract fuzzing
  remains under `@pytest.mark.slow`.
- **Re-evaluation triggers:** Revisit Hegel if (a) Hegel reaches stable
  `1.0.0` with full tier-1 platform wheels, (b) `schemathesis` adopts Hegel
  or drops its hard `hypothesis` dependency, or (c) the blueprint adopts
  Antithesis simulation workloads or multi-threaded concurrent stateful testing
  (`max_concurrency > 1`, `tc.clone()`).

## Alternatives considered

- **Adopt `hegeltest` (`0.5.4`) now** — rejected: pre-1.0 Beta (`3 - Alpha` on
  PyPI, `0.N.0` breaking releases), missing Intel macOS wheel, cannot replace
  `hypothesis` while `schemathesis` requires `hypothesis<7,>=6.130.12`, and
  contradicts Hegel's own recommendation for standard CI suites.
- **Add coverage-guided fuzzing (`atheris`)** — rejected: requires libFuzzer /
  C-extension compilation and long-running fuzzing harnesses better suited to
  untrusted binary parsers than a pure-Python application blueprint.
- **Rely exclusively on example-based tests beyond the two existing round-trips**
  — rejected: misses combinatorial edge cases in path resolution, layered
  config degradation, markup/delimiter escaping, and LRU/TTL cache state
  transitions, as demonstrated by the two CLI bugs caught during expansion.
