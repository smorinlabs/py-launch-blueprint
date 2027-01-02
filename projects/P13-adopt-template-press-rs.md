# P13 — Adopt template-press-rs

Run every press command here with the Rust release of `template-press`
instead of the Python 5.0.0. PR #647 adopted 6.0.2; 6.1.0 adds Linux ARM64,
and 7.1.0 is the current pin.

**References**

- **Trunk:** [PROJECTS.md](../PROJECTS.md)
- **Discussion:** [PR #647](https://github.com/smorinlabs/py-launch-blueprint/pull/647)
- **Prior art:** [template-press-rs](https://github.com/smorinlabs/template-press-rs)

**Status:** `[x]` complete; merged in [PR #647](https://github.com/smorinlabs/py-launch-blueprint/pull/647)
(6.0.2) and [PR #648](https://github.com/smorinlabs/py-launch-blueprint/pull/648) (6.1.0).

### Scope

- Pin `template-press==7.1.0` in the dev group and update every instruction
  that names the version or tells someone how to run `press`.
- Install and run `press` on Linux ARM64, which has wheels from 6.1.0.
- Keep `uv sync` working on Windows ARM64, which has no wheel. 5.0.0 was pure
  Python and ran there.

### Out of scope

- Changes to `template-press-rs`.
- The sibling entries: P16 in `ts-launch-blueprint` and P17 in
  `rs-launch-blueprint`.

### Open questions

- Resolved 2026-12-31: does the Rust release give the same `press verify` and
  `press rebrand` results as 5.0.0 on this repository? Yes, with the two
  differences listed under Notes. 6.0.0 failed to publish, so 6.0.2 was tested.

### Tests & Tasks

- [x] [P13-TS01] The bootstrap skill and its README name the version pinned in `pyproject.toml`.
- [x] [P13-TS02] `uv.lock` omits `template-press` only on `aarch64` and `ARM64`; there the pre-push hook and `just ci-local` skip with a notice and `just press-verify` fails with one. Other platforms always run `press`.
- [x] [P13-T01] Compare 5.0.0 with 6.0.2 on commit `303ea87`.
- [x] [P13-T02] Change the pin, add the platform marker, and run `uv lock`.
- [x] [P13-T03] Update the skill, `README.md`, `AGENTS.md` and the docs.
- [x] [P13-T04] Pass `just check`, `press verify`, `tests/bootstrap`, and the skill's documented commands on a throwaway clone.
- [x] [P13-T05] Open the PR, pass CI, resolve review threads, and merge.
- [x] [P13-TS03] `uv.lock` has both Linux ARM64 wheels and omits `template-press` only on Windows ARM64 (replaces the `aarch64` half of TS02); Linux ARM64 always runs `press`.
- [x] [P13-T06] Move the pin, `uv.lock`, guards and instructions to 6.1.0.
- [x] [P13-T07] Compare 6.0.2 with 6.1.0, and test 6.1.0 on native Linux ARM64.
- [x] [P13-T08] Open the 6.1.0 PR, pass CI, resolve review threads, and merge.
- [x] [P13-T09] Move the pin, `uv.lock` and instructions to 7.0.0. It removes sample commands this repository never used; `press verify --json` output is identical to 6.1.0.
- [x] [P13-T10] Move the pin, `uv.lock` and instructions to 7.1.0. `press verify` now checks the rules and reports which shapes of names work.

### Automated Verification

- `press-verify` and `bootstrap-acceptance` pass on the PR.

### Notes

**Comparison on commit `303ea87`, macOS arm64:**

- `press verify`: identical output, JSON and exit code on the clean tree, with
  a planted leak, with an undeclared `README.md`, and with an invalid rules file.
- `press rebrand`: identical trees (315 files: content, modes and git status).
  Only the receipt's timestamp and temporary path differ.
- Difference 1: with `substring_rewrite_fields` emptied, both exit 1 and flag
  the same 14 files. 6.0.2 refuses before it rewrites anything and reports them
  as `undeclared_names` instead of `surviving`.
- Difference 2: 6.0.2 no longer prints the advisory that all files under
  `examples/` will be rewritten. The rewrite itself is the same.

**Local `press verify` time:** 8.33s with 5.0.0 and 1.39s with
6.0.2 (median of 3 warm runs each). The idea stub recorded 6.15s and 1.54s from
the upstream README. The CI baseline for the `press-verify` job was 36s on `main`;
the first run of PR #647 took 26s, with its `press verify` step down from 17s to 6s.

**ARM64 with 6.0.2:** a source build (`cargo install --locked template-press-cli --version
6.0.2`) is the only route there, and is untested. No registry or GitHub release has a prebuilt ARM64 Linux or ARM64
Windows binary for 6.0.2. Resolution for those platforms was checked with
`uv sync --python-platform`, not on ARM64 Linux hardware.

**6.0.2 against 6.1.0 on commit `db2838f`, macOS arm64:** `press verify` gave
identical output and exit codes on a clean tree, with an invalid rules file
(exit 2), and with `substring_rewrite_fields` emptied (exit 1). `press rebrand`
gave identical trees (315 files: content and modes), apart from the receipt.

**Linux ARM64 with 6.1.0:** tested in an Ubuntu 24.04 virtual machine on
Apple Silicon (native `aarch64`, not emulated). `just setup`, `just check`,
`press verify`, the pre-push `press-verify` job, `tests/bootstrap`, and the
skill's step 4-6 commands on a throwaway project all pass. The musl wheel passes
`press verify` in an Alpine 3.25 chroot. On bare Ubuntu, `just setup` first
stopped because lefthook's launcher needs `node`; installing Node.js fixed it.
That gap is separate from `template-press`. CI has no ARM64 Linux job.
