# Copyright (c) 2025, Steve Morin
#
# Permission is hereby granted, free of charge, to any person obtaining a copy of
# this software and associated documentation files (the "Software"), to deal in
# the Software without restriction, including without limitation the rights to
# use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
# the Software, and to permit persons to whom the Software is furnished to do so,
# subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
# FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
# COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
# IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
# CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

"""CLI presentation layer (thin). Formats ``core`` results; no business logic.

Ships behind the ``cli`` extra (``pip install 'py-launch-blueprint[cli]'`` /
``uv sync --extra cli``).
"""

import sys
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from py_launch_blueprint.cli.main import cli as cli

_CLI_EXTRA_TOP_LEVEL_MODULES = frozenset(
    {"click", "rich", "structlog", "requests", "tomli_w"}
)
_CLI_EXTRA_ERROR = (
    "the CLI requires the 'cli' extra: "
    "pip install 'py-launch-blueprint[cli]' (or: uv sync --extra cli)"
)

__all__ = ["cli", "main"]


def _load_cli() -> Any:  # noqa: ANN401 - click.Group when [cli] extra is installed
    try:
        from py_launch_blueprint.cli.main import cli as click_cli
    except ModuleNotFoundError as exc:
        if exc.name and exc.name.split(".")[0] in _CLI_EXTRA_TOP_LEVEL_MODULES:
            raise ModuleNotFoundError(_CLI_EXTRA_ERROR) from exc
        raise
    return click_cli


def main() -> None:
    """Console-script entrypoint (``plbp``) with clean missing-extra reporting."""
    try:
        click_cli = _load_cli()
    except ModuleNotFoundError as exc:
        if str(exc) == _CLI_EXTRA_ERROR:
            print(f"Error: {exc}", file=sys.stderr)
            raise SystemExit(1) from exc
        raise
    click_cli()


def __getattr__(name: str) -> Any:  # noqa: ANN401 - lazy module attribute protocol
    if name == "cli":
        return _load_cli()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
