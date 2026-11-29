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

"""Pure domain and result models — the shared data contract across adapters.

Every model here is a plain Pydantic :class:`~pydantic.BaseModel` with zero
terminal, Rich, or web-framework presentation concerns (ADR 0020). Driving
adapters own how these models render:

* The CLI maps models to text/Markdown tables in ``cli/renderers.py`` and
  serializes JSON via ``model_dump_json``.
* The web service returns them directly as JSON / OpenAPI response schemas.
"""

from typing import Literal

from pydantic import BaseModel

__all__ = [
    "CheckStatus",
    "ConfigPath",
    "ConfigValue",
    "DiagnosticsBundle",
    "DoctorCheck",
    "DoctorReport",
    "Project",
    "ProjectList",
]


class Project(BaseModel):
    """A single Py project."""

    id: str
    name: str
    workspace: str | None = None


class ProjectList(BaseModel):
    """A collection of projects."""

    projects: list[Project]


class ConfigValue(BaseModel):
    """A single resolved configuration value and where it came from."""

    key: str
    value: str | None = None
    source: str | None = None


class ConfigPath(BaseModel):
    """The location of the config file and whether it exists on disk."""

    path: str
    exists: bool


type CheckStatus = Literal["ok", "warn", "error"]


class DoctorCheck(BaseModel):
    """One diagnostic check result."""

    name: str
    status: CheckStatus
    detail: str


class DoctorReport(BaseModel):
    """Aggregated environment and configuration diagnostics."""

    checks: list[DoctorCheck]

    def has_error(self) -> bool:
        """Return True when any diagnostic check failed with ``error``."""
        return any(c.status == "error" for c in self.checks)


class DiagnosticsBundle(BaseModel):
    """Redacted environment snapshot for issue reports.

    Everything a maintainer needs to reproduce a setup problem, nothing the
    user would regret pasting into a public issue: secrets are redacted at
    collection time (see ``diagnostics.build_bundle``), and log *contents*
    are deliberately excluded — only the sink path is included.
    """

    version: str
    python: str
    platform: str
    checks: list[DoctorCheck]
    settings: dict[str, dict[str, str]]
    config_path: str
    config_exists: bool
    loaded_paths: list[str]
    token_present: bool
    token_source: str | None
    env: dict[str, str]
    log_file: str
