# 0020. Library-first core isolation, minimal base dependencies, and split-ready enforcement

- **Status:** Accepted
- **Date:** 2026-11-28
- **Deciders:** Steve Morin (maintainer)
- **Supersedes:** [0010](0010-rich-row-variant-on-result-models.md)
- **Related:** [0015](0015-one-logging-pipeline-two-profiles.md),
  [0017](0017-hexagonal-core-and-boundary-enforcement.md) (closes HEX-15),
  [0018](0018-hook-ci-parity-and-boundary-gate.md)

## Context

`py-launch-blueprint` already separated `core/`, `cli/`, `web/`, and
`composition.py`, and enforced inward-only imports with `import-linter`,
`tach`, and Ruff `TID251`. However, five gaps prevented `core/` from acting as
a truly standalone Python library (and kept `cli/` coupled to `core/`):

1. `core/format.py` imported `rich.markup.escape`, and `core/models.py` baked
   `CLIResult` (`table_columns`, `table_rows`, `table_rows_rich`, `human_note`)
   onto shared result models (compromise accepted in ADR 0010, deferred as
   HEX-15 in ADR 0017).
2. `core/errors.py` carried POSIX CLI `ExitCode`, `core/diagnostics.py`
   imported `__version__` upward from the package root and embedded a `--token`
   CLI flag hint, and `core/logging.py` coupled `core` to `structlog` and a
   soft `opentelemetry.trace` import.
3. `pyproject.toml` listed `click`, `rich`, `requests`, `structlog`, and
   `tomli-w` unconditionally in base `dependencies` (17 packages total).
4. Driving adapters (`cli/`, `web/`) imported deep `core.*` submodules instead
   of a locked public interface, and `tach.toml` defined no `[[interfaces]]`.
5. CI never tested a base-only (no-extras) install, never inspected wheel
   contents or `Requires-Dist`, never tested literal removal of `cli/` or
   `web/`, and had no static Python public-API breaking-change check.

## Decision

Keep `py-launch-blueprint` shipping as **one Python distribution** today while
enforcing library-first isolation so extracting `cli/` or `web/` into separate
packages in a future `uv` workspace monorepo is mechanical:

1. **Minimal `pydantic`-only base distribution (5 packages total):**
   - Base `[project].dependencies` contains only `pydantic>=2.0.0`.
   - Optional capabilities and driving adapters ship behind explicit extras:
     `http` (`requests`), `config` (`tomli-w`), `logging` (`structlog`),
     `cli` (`click`, `rich`, `requests`, `structlog`, `tomli-w`),
     `web` (FastAPI stack + `requests`, `structlog`), `otel`, and `all`.
   - Missing optional dependencies raise actionable `ModuleNotFoundError`
     messages naming the exact extra; the `plbp` console script points to
     `py_launch_blueprint.cli:main` and exits cleanly with guidance if `[cli]`
     is absent.
2. **Scrub CLI, web, and logging-sink concerns out of `core/`:**
   - Supersede ADR 0010 and close HEX-15: move `CLIResult` tabulation to
     `cli/renderers.py` (`@singledispatch`) and `rich_link`/`relative_time` to
     `cli/format.py`; leave `core/models.py` as pure Pydantic models.
   - Move `ExitCode` and error-to-exit mapping to `cli/exit_codes.py`.
   - Resolve `VERSION` inside `core/_version.py` so `core` has zero upward
     imports to the package root.
   - Move the shared `structlog` pipeline to `py_launch_blueprint/logging.py`
     with an `extra_processors` hook (injected by `web/logging.py` for OTel
     trace context) and `ExtraAdder()` in `foreign_pre_chain`; `core/` emits
     solely via stdlib `logging.getLogger(__name__)` with a `NullHandler`.
3. **Public library facade and deny-internals-by-default boundaries:**
   - Top-level `py_launch_blueprint/__init__.py` re-exports `__version__`, the
     public `core` library API, `create_core`, and `build_projects_service`
     with zero eager imports of optional extras.
   - `cli/` and `web/` import solely from `py_launch_blueprint.core`,
     `py_launch_blueprint.composition`, and `py_launch_blueprint.logging`.
   - Enforce mechanically via `tach.toml` (`forbid_circular_dependencies`,
     `visibility`, `[[interfaces]]` on `core`, and `tach check-external`),
     expanded `[tool.importlinter]` contracts, root-level Ruff `TID251`
     (removing `src/.../core/ruff.toml` so no config leaks into wheels), and
     negative-probe + AST meta-tests (`tests/meta/test_library_boundaries.py`).
4. **Packaging, removability, and public-API compatibility gates:**
   - `scripts/pack_check.py` (`just pack-check`) inspects built wheel/sdist
     contents and `METADATA`, then runs isolated `--no-dev` venv smoke tests
     for base-only, `[cli]`, and `[web]` installs.
   - `scripts/check-removable.sh` (`just check-removable`) literally deletes
     `cli`, `web`, and `cli web` in a scratch copy and verifies core tests,
     isolated `ty`, boundaries, and base wheel packaging pass.
   - `scripts/check_api_compat.py` (`just api-check`) runs `griffe check`
     against the latest post-ADR-0020 Git tag (skipping cleanly before the
     first baseline tag or in freshly stamped `template-press` repos).
   - Both `check-removable` and `griffe check` fold into existing CI jobs
     (`build-smoke` and `typecheck`) to respect `P12` (zero new billed CI jobs).

## Consequences

- **Breaking change (`v5.0.0`):** CLI users install `py-launch-blueprint[cli]`
  (or `uvx --from 'py-launch-blueprint[cli]' plbp`), and library callers
  wanting the live HTTP adapter or TOML config writer install `[http]` or
  `[config]`.
- **Easier:** Base library installs shrink from 17 to 5 packages; `core/` has
  zero upward or framework coupling; splitting `cli/` or `web/` into separate
  packages in a `uv` workspace monorepo is proven possible on every PR.
- **Harder / cost:** Optional-extra guards and per-layer test skips must be
  maintained, and `tach.toml` `[[interfaces]]` must stay aligned with
  `core.__all__` (enforced by `tests/meta/test_library_boundaries.py`).
