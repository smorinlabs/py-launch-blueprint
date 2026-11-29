# Project Structure

The Py Launch Blueprint project follows a modular and organized directory layout to ensure maintainability and scalability. This section provides an overview of the directory structure and the purpose of each directory and file.

## Directory Layout

The project is organized into the following directories:

```
py-launch-blueprint/
├── tests/                          # Test files
├── docs/                           # Documentation files
├── Justfile                        # Just task runner configuration
├── Makefile                        # Makefile for building the project
└── src/py_launch_blueprint/        # Source code for the project
```

Detailed version of the project structure:


```
py-launch-blueprint/
├── .github/                        # GitHub configuration files & Actions workflows
├── .flox/                          # Flox environment (optional toolchain provisioner; ADR 0005)
├── docs/                           # Documentation files (ADRs, design specs, Sphinx source)
│   └── source/                     # Sphinx source files
│       ├── about/                  # Project context and design decisions
│       ├── library/                # Python library quickstart, extras & autodoc reference
│       ├── tasks/                  # Step-by-step workflows
│       ├── tools/                  # Technical tooling reference
│       ├── tutorials/              # Guided learning paths
│       ├── web/                    # FastAPI web service documentation
│       ├── reference/              # Technical references
│       └── contributing/           # Contribution guidelines
├── examples/                       # Runnable library examples (minimal & HTTP client)
├── press/                          # template-press identity rules and reset stubs
├── scripts/                        # Packaging, removability, API compat, release & setup helpers
├── src/py_launch_blueprint/        # Source code for the project
│   ├── __init__.py                 # Public library facade (re-exports core + create_core)
│   ├── composition.py              # Composition root (create_core, build_projects_service)
│   ├── logging.py                  # Shared structlog pipeline (behind the `logging` extra)
│   ├── py.typed                    # PEP 561 typing marker
│   ├── core/                       # Pure library core (pydantic-only base dep, tach interface)
│   ├── cli/                        # Click/Rich CLI adapter (behind the `cli` extra)
│   └── web/                        # FastAPI web service adapter (behind the `web` extra)
├── tests/                          # Test suite split by architectural layer
│   ├── core/                       # Pure core library & port-contract tests
│   ├── cli/                        # CLI tests + help snapshots
│   ├── web/                        # Web API, OpenAPI snapshot & contract tests
│   ├── logging/                    # Shared structlog pipeline tests
│   ├── meta/                       # Boundary, public-API, workflow & hygiene meta-tests
│   └── release/                    # Release automation tests (Bun)
├── Dockerfile                      # Production container image for the web service
├── EXAMPLECLI.md                   # Example CLI walkthrough
├── EXAMPLEWEB.md                   # Example web service walkthrough
├── Justfile                        # Just task runner configuration
├── Makefile                        # Level 1 bootstrap (uv + just)
├── lefthook.yml                    # Git hooks configuration (lefthook)
├── mise.toml                       # mise toolchain (optional provisioner; ADR 0005)
├── pyproject.toml                  # Package metadata, extras, Ruff, ty, import-linter
├── tach.toml                       # Module boundaries, public interfaces & external deps
└── README.md                       # Project overview and navigation
```

## Directory Descriptions

### .github/

Contains GitHub-specific configuration files, including GitHub Actions workflows and issue templates.

### docs/

Contains all documentation files, including Sphinx source files, static assets, and built documentation.

### src/py_launch_blueprint/

Contains the source code for the project, organized into the `cli/`, `core/`, and `web/` layers.

### tests/

Contains test files for the project, organized under `tests/cli/`, `tests/core/`, and `tests/web/`.

### .gitignore

Specifies files and directories to be ignored by Git.

### lefthook.yml

Configuration file for lefthook Git hooks to ensure code quality and consistency.

### .python-version

Specifies the Python version used for the project.

### .readthedocs.yaml

Configuration file for Read the Docs to build and host the documentation.

### .vscode/

Contains VS Code-specific configuration files, including recommended extensions.

### CLAUDE.md

Contains documentation for the CLAUDE tool.

### CODE_OF_CONDUCT.md

Specifies the code of conduct for contributors to the project.

### CONTRIBUTING.md

Provides guidelines for contributing to the project.

### EXAMPLECLI.md

Contains documentation for the example CLI tool.

### EXAMPLEWEB.md

Contains documentation for the example FastAPI web service (the `web` extra).

### Justfile

Configuration file for the Just task runner to manage development tasks.

### Makefile

Contains build instructions for the project.

### PULL_REQUEST_TEMPLATE.md

Template for pull requests to ensure consistency and completeness.

### pyproject.toml

Configuration file for the project, including dependencies and build settings.

### CONTRIBUTORS.md

Optional contributor roster. Generation removes the blueprint roster and its
automation state. Running `just contributors` explicitly creates a project-local
roster; see [contributor tracking](../contributing/index.md#tracking-contributors).

### README.md

Provides an overview of the project and serves as a navigation hub for the documentation.

### SECURITY.md

Specifies the security policy for the project.
