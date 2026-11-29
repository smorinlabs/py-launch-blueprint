#!/usr/bin/env bash
# Prove that driving adapters (`cli`, `web`, or both) can be literally deleted
# from a scratch copy of the repo while `core` builds, typechecks, passes
# boundary checks, passes core tests, and passes isolated wheel/sdist consumer
# smoke tests (ADR 0020 — mirrors ts-launch-blueprint/scripts/check-removable.sh).
#
# Usage:
#   bash scripts/check-removable.sh cli
#   bash scripts/check-removable.sh web
#   bash scripts/check-removable.sh cli web

set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "usage: $0 <cli|web> [cli|web ...]" >&2
  exit 2
fi

for target in "$@"; do
  case "$target" in
    cli|web) ;;
    *)
      echo "ERROR: unsupported removable target '$target' (expected: cli or web)" >&2
      exit 2
      ;;
  esac
done

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/py-check-removable.XXXXXX")"
trap 'rm -rf "$SCRATCH"' EXIT

echo "==> Copying repository into $SCRATCH (removing: $*)..."
# Copy tracked + unignored files, excluding heavy/ephemeral directories.
(
  cd "$ROOT"
  git ls-files -co --exclude-standard -z \
    | while IFS= read -r -d '' file; do
        [ -L "$file" ] || [ -e "$file" ] || continue
        case "$file" in
          .venv/*|node_modules/*|dist/*|build/*|htmlcov/*|.git/*) continue ;;
        esac
        mkdir -p "$SCRATCH/$(dirname "$file")"
        cp -Pp "$file" "$SCRATCH/$file"
      done
)

cd "$SCRATCH"
git init -q --initial-branch=main
git config user.name "Removable Check"
git config user.email "removable@example.invalid"

# Resolve module name dynamically from pyproject.toml (template-press safe).
MODULE_NAME="$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["tool"]["uv"]["build-backend"]["module-name"])')"

# Delete requested adapters and prune only their declared entries in scratch
# tach.toml / pyproject.toml so static boundary checkers stay valid for the
# remaining modules.
python3 - "$MODULE_NAME" "$@" <<'PY'
import re
import shutil
import sys
import tomllib
from pathlib import Path

module_name = sys.argv[1]
targets = set(sys.argv[2:])

for target in sorted(targets):
    shutil.rmtree(Path("src") / module_name / target, ignore_errors=True)
    shutil.rmtree(Path("tests") / target, ignore_errors=True)

# Prune deleted adapter entries from scratch tach.toml.
tach_path = Path("tach.toml")
if tach_path.exists():
    lines = tach_path.read_text(encoding="utf-8").splitlines(keepends=True)
    out: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].strip() == "[[modules]]":
            block = [lines[i]]
            i += 1
            while i < len(lines) and not lines[i].lstrip().startswith("["):
                block.append(lines[i])
                i += 1
            block_text = "".join(block)
            skip = any(
                f'path = "{module_name}.{t}"' in block_text for t in targets
            )
            if not skip:
                out.extend(block)
        else:
            out.append(lines[i])
            i += 1
    tach_path.write_text("".join(out), encoding="utf-8")

# Prune deleted adapter contracts/scripts from scratch pyproject.toml.
pyproject_path = Path("pyproject.toml")
text = pyproject_path.read_text(encoding="utf-8")

if "cli" in targets:
    # Remove [project.scripts] block pointing into cli.
    text = re.sub(
        r"(?ms)^\[project\.scripts\]\n.*?(?=^\[|\Z)",
        "",
        text,
    )

# Rewrite [tool.importlinter] contracts cleanly for remaining adapters.
pyproject = tomllib.loads(text)
remaining_adapters = [t for t in ("cli", "web") if t not in targets]
new_contracts: list[str] = [
    "[tool.importlinter]\n",
    f'root_package = "{module_name}"\n',
    "include_external_packages = true\n\n",
]

forbidden_internal = [f'"{module_name}.{t}"' for t in remaining_adapters] + [
    f'"{module_name}.logging"',
    f'"{module_name}.composition"',
]
new_contracts.append(
    "[[tool.importlinter.contracts]]\n"
    'name = "core never imports remaining adapters, logging, or composition"\n'
    'type = "forbidden"\n'
    f'source_modules = ["{module_name}.core"]\n'
    f"forbidden_modules = [{', '.join(forbidden_internal)}]\n\n"
)
if len(remaining_adapters) == 2:
    new_contracts.append(
        "[[tool.importlinter.contracts]]\n"
        'name = "cli and web are independent of each other"\n'
        'type = "independence"\n'
        f'modules = ["{module_name}.cli", "{module_name}.web"]\n\n'
    )
if remaining_adapters:
    srcs = ", ".join(f'"{module_name}.{t}"' for t in remaining_adapters)
    new_contracts.append(
        "[[tool.importlinter.contracts]]\n"
        'name = "driving adapters never import concrete core adapters directly"\n'
        'type = "forbidden"\n'
        f"source_modules = [{srcs}]\n"
        f'forbidden_modules = ["{module_name}.core.adapters"]\n'
        "allow_indirect_imports = true\n\n"
    )
new_contracts.append(
    "[[tool.importlinter.contracts]]\n"
    'name = "core layering: errors < models < ports < services < adapters"\n'
    'type = "layers"\n'
    "layers = [\n"
    f'  "{module_name}.core.adapters",\n'
    f'  "{module_name}.core.services",\n'
    f'  "{module_name}.core.ports",\n'
    f'  "{module_name}.core.models",\n'
    f'  "{module_name}.core.errors",\n'
    "]\n\n"
)
new_contracts.append(
    "[[tool.importlinter.contracts]]\n"
    'name = "core does not import CLI, web, or observability frameworks"\n'
    'type = "forbidden"\n'
    f'source_modules = ["{module_name}.core"]\n'
    'forbidden_modules = ["click", "rich", "typer", "fastapi", "uvicorn", "starlette", "httpx", "pydantic_settings", "fastapi_pagination", "slowapi", "prometheus_fastapi_instrumentator", "opentelemetry", "structlog"]\n'
)

idx = text.index("[tool.importlinter]")
text = text[:idx] + "".join(new_contracts)
pyproject_path.write_text(text, encoding="utf-8")
PY

echo "==> Syncing base + dev environment (zero adapter extras)..."
uv sync --locked --group dev

echo "==> Running core tests without removed adapters ($*)..."
uv run --no-sync pytest tests/core -q

echo "==> Running isolated ty check on core/..."
uv run --no-sync ty check "src/${MODULE_NAME}/core/"

echo "==> Running boundary checks (ruff, lint-imports, tach)..."
uv run --no-sync ruff check .
uv run --no-sync lint-imports
uv run --no-sync tach check

echo "==> Running base wheel/sdist build & isolated library smoke test..."
uv run --no-sync python scripts/pack_check.py --base-only

echo "PASS: check-removable succeeded with ($*) removed."
