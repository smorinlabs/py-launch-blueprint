# CI/CD with GitHub Actions

The checked-in workflows are the source of truth. CI validates the project;
release workflows publish only after their separate release triggers and setup.

## Pull-request and merge checks

The main workflow is `.github/workflows/ci.yml`. It runs for pull requests to
`main`, pushes to `main`, and the merge queue's `merge_group` event.

| Check | What it validates |
|---|---|
| `changes` | Detects changed surfaces (`core`, `cli`, `web`, `logging`, `meta`, `container`, `packaging`, `removable`, `docs`, `workflows`, `yaml`, `openapi`, `release`, `release_tooling`) on `ubuntu-slim`. Docs-only PRs and docs-only merges skip heavy jobs; release-please version bumps run only `static` and `build-smoke`. |
| `static` | Runs Ruff, `ty`, Bandit, import-linter, Tach, Griffe API compatibility, Actionlint, Yamllint, Commitlint, `oasdiff` OpenAPI breaking checks, Sphinx `-W`, Taplo, ShellCheck, Codespell, EditorConfig, and the large-file guard in one job with GitHub annotations and a unified `$GITHUB_STEP_SUMMARY` scoreboard. |
| `release-generation` | Runs the release generator tests (`bun test tests/release`) when the generator, its tests, its Bun toolchain or `release-please-config.json` change. |
| `test` | Dynamic OS/Python matrix: Linux/Python 3.13 runs full branch coverage + folded OTel tests (`web`/`logging`); macOS, Windows, and Python 3.14 run affected non-meta code suites. Set repo variable `CI_PR_OS_MATRIX=linux-only` on budget-constrained private repos to run cross-OS legs only on `merge_group` / `main`. |
| `build-smoke` | Builds wheel and source archives (`pack_check.py`) and validates adapter removability (`check-removable.sh`). |
| `container-check` | Builds and smoke-tests the web container image when container inputs change. |
| `ci-ok` | Aggregates all preceding jobs on `ubuntu-slim` and prints the top-level workflow scoreboard. |

Coverage is collected and uploaded from the Linux/Python 3.13 test job.
Other test jobs validate runtime compatibility without uploading duplicate coverage.
Python 3.13 remains the minimum supported version and default development interpreter.

Standalone workflows remain for `press-verify` (required alongside `ci-ok`),
secret scanning, dependency review, CodeQL, container release publishing, and
optional AI review. Required check names come from GitHub branch protection and
repository rules; keep those rules aligned when renaming or removing jobs.

## Reproduce the checks locally

Run these commands from the repository root:

```bash
just setup
just check
uv run --locked press verify
```

The locked command matches the pre-push hook and generated CI. To reproduce
the template's verification workflow, run this command in the template.

```bash
uvx --prerelease disallow --isolated --refresh-package template-press --from 'template-press<8' press verify
```

`press` is not installed on Windows ARM64, because
[template-press](https://pypi.org/project/template-press/) has no prebuilt
binary for it. Skip that command there; the `press-verify` workflow runs it.

`just setup` installs the native tools, locked development/web dependencies and
Lefthook hooks. See [Setting Up Development](setting_up_development.md) for
fresh-machine setup.

To reproduce a CI test job, select its Python version and include slow tests:

```bash
uv sync --locked --python 3.14 --group dev --extra web
uv run --no-sync pytest -m "not live" -n auto
```

Use `3.13` instead to reproduce the minimum-version job. `--locked` requires the
committed dependency resolution; `--no-sync` then uses that prepared environment.
This switches the local environment's interpreter. Run `just setup` afterward
to restore the default selected by `.python-version`.

## Scheduled dependency checks

`.github/workflows/canary.yml` runs weekly and supports manual dispatch. It
tests Python 3.13 and 3.14 against newly resolved allowed dependency versions.
Its `uv sync --upgrade` is intentional: ordinary PR CI uses the lock, while
the canary detects future dependency incompatibilities. The canary is not a
required PR check and does not commit its temporary lock changes.

## Blueprint generation acceptance

Before rebranding, `.github/workflows/bootstrap-acceptance.yml` provisions the
native toolchain and runs `tests/bootstrap` weekly, on manual dispatch, and
for every pull request that can affect a generated project. For each of several
shapes of project names, it generates a fresh application, runs its setup and
checks, builds documentation and distributions,
and exercises its CLI and web health endpoint. It creates no GitHub repository
and publishes nothing. Generic CI continues to exclude these live tests.

Generation removes this blueprint-only workflow and its tests. Application
maintainers should add acceptance tests for their own application behavior.

## Releases

`.github/workflows/release-please.yml` prepares release PRs after pushes to
`main`. Tagged releases trigger `publish.yml`, which publishes to TestPyPI
before PyPI. `publish-container.yml` checks containers on PRs and publishes
stable release images separately. Configure the required services before the
first release; see [release instructions](https://github.com/smorinlabs/py-launch-blueprint/blob/main/docs/RELEASE.md).
