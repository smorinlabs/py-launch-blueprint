---
name: property-based-testing-hegel-evaluation
topic: 02-property-based-testing-hegel
date: 2026-12-06
status: current
tooling_versions:
  libhegel: "0.53.3 (2026-12-01)"
  hegeltest_python: "0.5.4 (2026-12-01)"
  hegel_typescript: "@hegeldev/hegel 0.6.3 (2026-12-01)"
  hegeltest_rust: "0.54.3 (2026-12-01)"
  hypothesis: "6.168.3 locked / 6.170.29 latest"
  schemathesis: "4.32.2 locked / 4.35.0 latest"
  fast_check: "4.11.0"
  proptest: "1.11.0 pinned / 1.12.0 latest"
confidence: high (empirically verified live 2026-12-06)
sources: primary (hegel.dev, github.com/hegeldev/hegel, PyPI, npm, crates.io, schemathesis metadata)
---

# Property-Based Testing Scope & Hegel Evaluation — Reference Leaf

Decision-ready reference evaluating **Hegel** (`https://hegel.dev`,
`https://github.com/hegeldev/hegel`) as a potential universal property-based
testing (PBT) engine across the Launch Blueprint family (Python, TypeScript,
and Rust), alongside the concrete PBT scope rubric for `py-launch-blueprint`.
All package versions, wheel matrices, dependency constraints, download counts,
and compatibility statements below were verified live on **2026-12-06**.

---

## 0. Executive Verdict

**Keep `hypothesis` + `schemathesis` in Python (and `fast-check` in TypeScript,
`proptest` in Rust). Defer Hegel across the blueprint family until any listed
re-evaluation trigger is met (stable `1.0.0`, Schemathesis compatibility, or an
Antithesis / concurrent stateful testing requirement).**

In Python specifically, adopting `hegeltest` today would *add* a second PBT
engine rather than replace Hypothesis, because `schemathesis` (`4.35.0`)
requires `hypothesis<7,>=6.130.12`. Meanwhile, Hegel itself is in **Beta**
with `0.N.0` breaking minor releases, its Python wheel lacks Intel macOS
coverage, and Hegel's own migration guide
(`frontends/python/docs/explanation/hypothesis.md`) recommends keeping
Hypothesis for existing CI suites unless targeting Antithesis.

---

## 1. Hegel Architecture & Current Maturity (Verified 2026-12-06)

- **Origin & license:** Universal PBT engine built by the creators of
  Hypothesis at Antithesis; MIT licensed (`https://github.com/hegeldev/hegel`).
- **Shared core:** Rust engine `libhegel` **v0.53.3** exposing a C ABI.
- **Official frontends (8):** `python`, `typescript`, `rust`, `go`, `cpp`,
  `java`, `csharp`/`fsharp`, and `ocaml` — all released **2026-12-01**.
- **Stability posture:** **Beta**. Minor `0.N.0` releases carry breaking API
  changes, and `https://hegel.dev/compatibility` explicitly advises teams to
  wait for `1.0.0` if API stability matters.

### Python frontend (`hegeltest` `0.5.4`)

| Dimension | Verified fact (2026-12-06) |
|---|---|
| PyPI package | `hegeltest` `0.5.4` (imported as `hegel`; PyPI `hegel` is an unrelated LLM package `0.0.3`) |
| PyPI trove classifier | `Development Status :: 3 - Alpha` |
| Packaging | PyO3 / maturin native wheel bundling `libhegel` |
| Wheel matrix (25 wheels) | CPython 3.11–3.15 on `manylinux` `x86_64`/`aarch64`, `macosx` `arm64`, `win` `amd64`/`arm64` |
| Platform gap | **No Intel macOS (`macosx x86_64`) wheel** |
| Strengths over Hypothesis | Concurrent stateful testing (`max_concurrency > 1`), `tc.clone()`, cross-language `gs.temporal` and Lark grammar generators, Antithesis workloads, shared engine/example DB across languages |
| Upstream guidance | `frontends/python/docs/explanation/hypothesis.md` recommends keeping Hypothesis for existing CI suites unless targeting Antithesis |

### Blockers for `py-launch-blueprint`

1. **Transitive Hypothesis lock-in via Schemathesis:** `schemathesis`
   (`4.35.0` latest; `4.32.2` locked) declares `hypothesis<7,>=6.130.12`.
   Replacing direct Hypothesis tests with `hegeltest` would still pull
   Hypothesis into `uv.lock`, leaving the template maintaining *two* PBT
   runtimes and example databases.
2. **Pre-1.0 churn for a template repository:** `0.N.0` breaking minor
   releases create ongoing churn for every generated fork and weekly canary
   run (`WL-012`), directly conflicting with the blueprint's stability bar.
3. **Native FFI & Intel macOS gap:** Bundling a native Rust shared library
   with no Intel macOS wheel adds platform friction compared to pure-Python
   Hypothesis (`6.170.29` latest / `6.168.3` locked).
4. **No unmet capability today:** The template does not target Antithesis
   autonomous simulation workloads or multi-threaded concurrent stateful
   testing (`max_concurrency > 1`). Hypothesis's `RuleBasedStateMachine`
   already covers single-process stateful seams (such as `IdempotencyMiddleware`).

---

## 2. Cross-Blueprint Comparison (Launch Blueprint Family)

| Blueprint | Incumbent stack | Hegel frontend | Verdict |
|---|---|---|---|
| **Python** (`py-launch-blueprint`) | `hypothesis` (`6.168.3` locked / `6.170.29` latest) + `schemathesis` (`4.32.2` locked / `4.35.0` latest) | `hegeltest` `0.5.4` (PyO3/maturin, `3 - Alpha`, no Intel macOS wheel, cannot displace Hypothesis while Schemathesis is present) | **Keep `hypothesis` + `schemathesis`** |
| **TypeScript** (`ts-launch-blueprint`) | `fast-check` (`4.11.0`, ~315M/mo npm downloads, pure JS `pure-rand`, `fc.commands`, `fc.scheduler()`) | `@hegeldev/hegel` `0.6.3` (~1.6M/mo npm downloads, `koffi` native FFI + platform `optionalDeps`, no `darwin-x64`) | **Keep `fast-check`** |
| **Rust** (`rs-launch-blueprint`) | `proptest` (`1.11.0` pinned / `1.12.0` latest, 14,694 reverse deps) | `hegeltest` `0.54.3` (117 reverse deps, MSRV 1.86, experimental Windows support, compute-heavy at `opt-level = 0`) | **Keep `proptest`; re-evaluate at `1.0.0`** |

Cross-language parity does **not** require a single PBT engine today: all three
blueprints already align conceptually (round-trip serialization, pure domain
parsers/resolvers, CLI rendering invariants, and stateful/contract properties)
using each ecosystem's mature, idiomatic standard.

---

## 3. High-ROI PBT Seams vs. Low-ROI Anti-Patterns

Applying PBT indiscriminately produces slow, brittle tests that mirror
implementation code. The blueprint applies PBT selectively at seams with a
clear mathematical or contract invariant:

### High-ROI Seams (Use Hypothesis / Schemathesis)

| Seam | Target module(s) | Invariant class |
|---|---|---|
| **Serialization round-trips** | `core/models.py`, `core/config.py` | `decode(encode(x)) == x` (`Project` JSON wire form, atomic TOML write→read) |
| **Path & environment resolution** | `core/paths.py` | Platform-parameterized precedence (`XDG_*` absolute overrides win on POSIX & Windows; relative/empty values always fall back; `XDG_CONFIG_DIRS` filters & preserves order) |
| **Config schema & security gates** | `core/config.py`, `core/settings.py` | Secret keys never load from TOML (`ADR 0002`); unknown keys never write files; invalid layer values degrade without crashing (`ADR 0004`); higher layers win |
| **CLI output renderers & formatters** | `cli/output.py`, `cli/renderers.py`, `cli/format.py` | Structural integrity over adversarial Unicode/delimiters/markup/ANSI: valid ANSI-free JSON, escaped GFM Markdown pipes & exact row counts, markup-safe plain TEXT, symmetric `relative_time` |
| **Stateful caches & middleware** | `web/idempotency.py` | `RuleBasedStateMachine` against a small `OrderedDict` reference model: replay fidelity, safe-method/error bypass, LRU eviction order, capacity bound `<= max_entries`, exact TTL boundary |
| **HTTP / OpenAPI contract fuzzing** | `web/app.py`, `web/problems.py` | Schemathesis `not_a_server_error` + RFC 9457 `application/problem+json` envelope check across all documented routes |

### Low-ROI Anti-Patterns (Prefer Example or Snapshot Tests)

- **Exact CLI `--help` layout and phrasing** — owned by Syrupy golden snapshots
  (`tests/cli/test_help_snapshots.py`).
- **One-off wiring / framework glue** (Click flag registration, FastAPI route
  mounting, logging handler setup, HTTP status-code table mappings) — deterministic
  example tests are faster, clearer, and fail with direct diffs.
- **Tautological properties** that duplicate the implementation line-for-line
  without an independent oracle, algebraic law, or simpler reference model.
- **Tests touching live network or slow external processes** — keep properties
  in-memory and fast (typically `< 5s` total with `deadline=None` in CI).

---

## 4. Re-evaluation Triggers

Re-open the Hegel evaluation when **any** of the following becomes true:

1. **Hegel reaches stable `1.0.0`** with semver stability guarantees and
   complete tier-1 platform wheels (including macOS/Windows parity).
2. **`schemathesis` adopts Hegel** as a backend (or drops its hard
   `hypothesis` requirement / is replaced), removing dual-engine lock-in.
3. **The blueprint adopts Antithesis simulation workloads** or introduces
   concurrent multi-threaded stateful invariants that require
   `max_concurrency > 1` or `tc.clone()`.
