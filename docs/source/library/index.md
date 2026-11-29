# Python Library Usage & API Reference

`py-launch-blueprint` ships as a **library-first** Python package (ADR 0020).
A bare install pulls only `pydantic` (5 packages total) with zero CLI, web,
HTTP, or logging-sink dependencies.

## Installation & Extras

| Install command | Installed capabilities |
| --- | --- |
| `pip install py-launch-blueprint` | Pure library: models, errors, `ProjectsRepository`, `ProjectsService`, `InMemoryProjectsRepository`, `create_core(source="memory")`, config reading (`tomllib`), diagnostics, stdlib `logging` (`NullHandler`). |
| `pip install 'py-launch-blueprint[http]'` | Adds `requests` for the live HTTP adapter (`create_core(source="api", token=...)` / `build_projects_service()`). |
| `pip install 'py-launch-blueprint[config]'` | Adds `tomli-w` for atomic TOML config writes (`set_config_value`, `update_config_values`, `write_config_data`). |
| `pip install 'py-launch-blueprint[logging]'` | Adds `structlog` for the shared `py_launch_blueprint.logging` pipeline. |
| `pip install 'py-launch-blueprint[cli]'` | Click/Rich CLI (`plbp`) plus `http`, `config`, and `logging`. |
| `pip install 'py-launch-blueprint[web]'` | FastAPI web service plus `http` and `logging`. |
| `pip install 'py-launch-blueprint[web,otel]'` | Web service plus OpenTelemetry tracing. |
| `pip install 'py-launch-blueprint[all]'` | Every optional extra combined. |

## Quickstart (Zero Extras)

Import the public facade directly from `py_launch_blueprint` (see also
`examples/minimal.py` and `examples/http_client.py`):

```python
from py_launch_blueprint import Project, create_core

core = create_core(
    source="memory",
    projects=[Project(id="1", name="Alpha", workspace="Platform")],
    workspaces={"Platform": "ws-1"},
)
projects = core.projects.list_projects(workspace="Platform")
project = core.projects.get_project("1")
```

To plug in a custom repository implementation, satisfy the
`ProjectsRepository` protocol and pass `create_core(repository=...)`.

## Architecture & Split-Readiness Guarantees

- **`core/` is a leaf:** `py_launch_blueprint.core` has zero dependencies on
  `cli/`, `web/`, `logging.py`, `composition.py`, or the top-level package.
- **Public interface enforcement:** `tach.toml` declares `[[interfaces]]` on
  `py_launch_blueprint.core`; `cli/` and `web/` import solely from
  `py_launch_blueprint.core`, `py_launch_blueprint.composition`, and
  `py_launch_blueprint.logging`.
- **Automated verification:** `just pack-check` validates wheel/sdist contents,
  `Requires-Dist`, and isolated base/CLI/web installs; `just check-removable`
  proves `cli`, `web`, or both can be deleted while `core` stays green;
  `just api-check` runs `griffe check` for public API breaking changes.

## Public API Reference

```{eval-rst}
.. automodule:: py_launch_blueprint
   :members:
   :imported-members:
   :undoc-members:
```
