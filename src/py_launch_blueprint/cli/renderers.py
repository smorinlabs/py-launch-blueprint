# Copyright (c) 2026, Steve Morin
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

"""CLI table view adapters for pure ``core`` result models (HEX-15 / ADR 0020).

``core`` models stay presentation-free Pydantic data contracts. This module
owns how each model tabulates for the CLI text and Markdown renderers via
:func:`to_table_view` (``functools.singledispatch``), keeping Rich markup
strictly inside ``cli``.
"""

from dataclasses import dataclass, field
from functools import singledispatch
from pathlib import Path

from pydantic import BaseModel

from py_launch_blueprint.cli.format import rich_link
from py_launch_blueprint.core import (
    ConfigPath,
    ConfigValue,
    DiagnosticsBundle,
    DoctorReport,
    ProjectList,
)

__all__ = ["TableView", "to_table_view"]


@dataclass(frozen=True, slots=True)
class TableView:
    """CLI tabular presentation of a core result model."""

    title: str | None = None
    columns: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    rich_rows: list[list[str]] | None = None
    human_note: str | None = None

    def effective_rich_rows(self) -> list[list[str]]:
        """Row cells for the *text* renderer (defaults to plain ``rows``)."""
        return self.rich_rows if self.rich_rows is not None else self.rows


@singledispatch
def to_table_view(result: BaseModel) -> TableView:
    """Adapt a core result model into a CLI :class:`TableView`."""
    raise TypeError(f"no CLI table renderer registered for {type(result).__name__}")


@to_table_view.register
def _project_list_view(result: ProjectList) -> TableView:
    return TableView(
        title=f"Projects ({len(result.projects)})",
        columns=["Name", "Workspace", "ID"],
        rows=[[p.name, p.workspace or "-", p.id] for p in result.projects],
        human_note="No projects found." if not result.projects else None,
    )


@to_table_view.register
def _config_value_view(result: ConfigValue) -> TableView:
    return TableView(
        columns=["Key", "Value", "Source"],
        rows=[
            [
                result.key,
                result.value if result.value is not None else "",
                result.source or "-",
            ]
        ],
    )


@to_table_view.register
def _config_path_view(result: ConfigPath) -> TableView:
    plain_rows = [[result.path, "yes" if result.exists else "no"]]
    rich_rows: list[list[str]] | None = None
    try:
        uri = Path(result.path).as_uri()
    except ValueError:  # relative path — no sensible file:// form
        rich_rows = plain_rows
    else:
        rich_rows = [[rich_link(result.path, uri), "yes" if result.exists else "no"]]
    return TableView(
        columns=["Config path", "Exists"],
        rows=plain_rows,
        rich_rows=rich_rows,
    )


@to_table_view.register
def _doctor_report_view(result: DoctorReport) -> TableView:
    return TableView(
        title="Diagnostics",
        columns=["Check", "Status", "Detail"],
        rows=[[c.name, c.status, c.detail] for c in result.checks],
    )


@to_table_view.register
def _diagnostics_bundle_view(result: DiagnosticsBundle) -> TableView:
    ok = sum(1 for c in result.checks if c.status == "ok")
    warn = sum(1 for c in result.checks if c.status == "warn")
    error = sum(1 for c in result.checks if c.status == "error")
    token = f"present ({result.token_source})" if result.token_present else "absent"
    return TableView(
        title="Diagnostics bundle",
        columns=["Field", "Value"],
        rows=[
            ["version", result.version],
            ["python", result.python],
            ["platform", result.platform],
            ["checks", f"{ok} ok / {warn} warn / {error} error"],
            ["config path", result.config_path],
            ["config exists", "yes" if result.config_exists else "no"],
            ["loaded configs", ", ".join(result.loaded_paths) or "-"],
            ["token", token],
            ["env", ", ".join(sorted(result.env)) or "-"],
            ["log file", result.log_file],
        ],
    )
