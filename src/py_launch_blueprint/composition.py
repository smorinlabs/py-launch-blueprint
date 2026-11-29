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

"""Composition root (HEX-04 / ADR 0020).

The single place that binds the abstract :class:`ProjectsRepository` port to a
concrete adapter and returns a wired :class:`ProjectsService`. Only the
top-level library facade and driving adapters (``cli``, ``web``) import this
module; nothing in ``core`` may (enforced by ``import-linter`` and ``tach``).

The live HTTP adapter (``core.adapters.py_api``) is imported lazily so
``create_core(source="memory")`` works on a minimal base install without the
``http`` extra.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, overload

from py_launch_blueprint.core import (
    InMemoryProjectsRepository,
    Project,
    ProjectsRepository,
    ProjectsService,
)

__all__ = [
    "DEFAULT_TIMEOUT",
    "Core",
    "build_projects_service",
    "create_core",
]

DEFAULT_TIMEOUT = 30  # seconds


@dataclass(frozen=True, slots=True)
class Core:
    """Wired core services container returned by :func:`create_core`."""

    projects: ProjectsService


def build_projects_service(
    token: str, timeout: int = DEFAULT_TIMEOUT
) -> ProjectsService:
    """Wire a :class:`ProjectsService` over the live Py API adapter.

    Requires the ``http`` extra (included in ``cli`` and ``web``).
    """
    from py_launch_blueprint.core.adapters.py_api import PyApiProjectsRepository

    return ProjectsService(PyApiProjectsRepository(token, timeout=timeout))


@overload
def create_core(
    *,
    source: Literal["memory"] = "memory",
    projects: Sequence[Project] | None = None,
    workspaces: Mapping[str, str] | None = None,
) -> Core: ...


@overload
def create_core(
    *,
    source: Literal["api"],
    token: str,
    timeout: int = DEFAULT_TIMEOUT,
) -> Core: ...


@overload
def create_core(
    *,
    repository: ProjectsRepository,
) -> Core: ...


def create_core(
    *,
    source: Literal["memory", "api"] = "memory",
    token: str | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    projects: Sequence[Project] | None = None,
    workspaces: Mapping[str, str] | None = None,
    repository: ProjectsRepository | None = None,
) -> Core:
    """Construct a wired :class:`Core` library instance.

    Supports three wiring modes:

    * ``source="memory"`` (default): uses :class:`InMemoryProjectsRepository`
      with zero optional dependencies.
    * ``source="api"``: wires the live HTTP adapter (requires ``token`` and
      the ``http`` extra).
    * ``repository=...``: injects a custom :class:`ProjectsRepository` port
      implementation.
    """
    if repository is not None:
        return Core(projects=ProjectsService(repository))
    if source == "api":
        if not token:
            raise ValueError("token is required when source='api'")
        return Core(projects=build_projects_service(token, timeout=timeout))
    repo = InMemoryProjectsRepository(
        projects=list(projects) if projects is not None else None,
        workspaces=dict(workspaces) if workspaces is not None else None,
    )
    return Core(projects=ProjectsService(repo))
