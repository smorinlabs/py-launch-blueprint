# P13 — Adopt template-press-rs

Switch press verify to the faster Rust template-press v6 once it is released

### Open questions

- Does 6.0.0 give the same `press verify` and `press rebrand` results as 5.0.0 on this repository?

### Notes

**Why:** `template-press-rs` is the Rust port of `template-press`. It ships to
PyPI under the same package name and keeps the `press` command. Its README
benchmark for `press verify` on this repository is 6.15s with Python 5.0.0 and
1.54s with the Rust version, about 4.0× faster.

**Blocked on:** the `template-press` 6.0.0 release. Its release PR,
[template-press-rs #24](https://github.com/smorinlabs/template-press-rs/pull/24),
was still open on 2026-12-30, and PyPI's latest version was 5.0.0. Start when
<https://pypi.org/project/template-press/> lists 6.0.0 or later.

**Current state (2026-12-30):** `pyproject.toml` pins `template-press==5.0.0` in
the dev group, and `press-verify.yml` runs it from `uv.lock`. That workflow
already runs on `ubuntu-slim` (PR #634), where the job took 36s.

**Next steps, once unblocked:**

1. Run `press verify` with 5.0.0 and 6.0.0 on the same commit and compare the findings.
2. Change the pin in `pyproject.toml`, then run `uv lock`.
3. Update the 5.0.0 references in `.claude/skills/new-python-project/SKILL.md`
   (including its version assertion) and that skill's `README.md`.
4. Run `uv run --locked press verify`, `just check`, and the `tests/bootstrap` rebrand tests.
5. Open the PR and compare the `press-verify` job time with the 36s baseline.

**Done when:** the pin is 6.0.0 or later, no 5.0.0 instructions remain, and
`press-verify` and `bootstrap-acceptance` pass.

**Sibling entries:** P16 in `ts-launch-blueprint` and P17 in `rs-launch-blueprint`.

<!-- Idea state. Minimal by convention.
     Promote with `project-refine P13` when ready. -->
