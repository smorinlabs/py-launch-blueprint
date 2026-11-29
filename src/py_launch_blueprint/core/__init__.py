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

"""Reusable library layer (the "core").

This package is the sole public interface for internal adapters (``cli``,
``web``, ``composition``, ``logging``) and carries only ``pydantic`` as an
unconditional runtime dependency (ADR 0020). It contains pure domain models,
transport-agnostic errors, abstract ports, services, an in-memory adapter,
and stdlib-backed config/path/diagnostics utilities.

Core emits diagnostic logs solely via stdlib ``logging`` and attaches a
:class:`logging.NullHandler` so importing the library never mutates a host
process's logging configuration.
"""

import logging as _logging

from py_launch_blueprint.core import paths
from py_launch_blueprint.core._version import VERSION
from py_launch_blueprint.core.adapters.in_memory import InMemoryProjectsRepository
from py_launch_blueprint.core.config import (
    TOKEN_ENV_VAR,
    Config,
    get_config_dir,
    get_default_config_path,
    get_file_value,
    load_config,
    read_config_for_write,
    set_config_value,
    update_config_values,
    write_config_data,
)
from py_launch_blueprint.core.diagnostics import (
    MIN_PYTHON,
    build_bundle,
    run_diagnostics,
)
from py_launch_blueprint.core.errors import (
    ERROR_CODE_API,
    ERROR_CODE_AUTH,
    ERROR_CODE_CONFIG,
    ERROR_CODE_INTERRUPT,
    ERROR_CODE_PROJECT_NOT_FOUND,
    ERROR_CODE_UNEXPECTED,
    ERROR_CODE_WORKSPACE_NOT_FOUND,
    APIError,
    AuthError,
    ConfigError,
    ProjectNotFoundError,
    PyError,
    WorkspaceNotFoundError,
)
from py_launch_blueprint.core.models import (
    CheckStatus,
    ConfigPath,
    ConfigValue,
    DiagnosticsBundle,
    DoctorCheck,
    DoctorReport,
    Project,
    ProjectList,
)
from py_launch_blueprint.core.paths import APP_NAME
from py_launch_blueprint.core.ports import ProjectsRepository
from py_launch_blueprint.core.services import ProjectsService
from py_launch_blueprint.core.settings import (
    LOG_LEVELS,
    LoggingSettings,
    OutputSettings,
    Settings,
    allowed_values,
    coerce_value,
    parse_key,
    writable_keys,
)

# Python packaging best practice: libraries attach NullHandler and never
# configure the root logger on import.
_logging.getLogger(__name__).addHandler(_logging.NullHandler())

__all__ = [
    "APP_NAME",
    "ERROR_CODE_API",
    "ERROR_CODE_AUTH",
    "ERROR_CODE_CONFIG",
    "ERROR_CODE_INTERRUPT",
    "ERROR_CODE_PROJECT_NOT_FOUND",
    "ERROR_CODE_UNEXPECTED",
    "ERROR_CODE_WORKSPACE_NOT_FOUND",
    "LOG_LEVELS",
    "MIN_PYTHON",
    "TOKEN_ENV_VAR",
    "VERSION",
    "APIError",
    "AuthError",
    "CheckStatus",
    "Config",
    "ConfigError",
    "ConfigPath",
    "ConfigValue",
    "DiagnosticsBundle",
    "DoctorCheck",
    "DoctorReport",
    "InMemoryProjectsRepository",
    "LoggingSettings",
    "OutputSettings",
    "Project",
    "ProjectList",
    "ProjectNotFoundError",
    "ProjectsRepository",
    "ProjectsService",
    "PyError",
    "Settings",
    "WorkspaceNotFoundError",
    "allowed_values",
    "build_bundle",
    "coerce_value",
    "get_config_dir",
    "get_default_config_path",
    "get_file_value",
    "load_config",
    "parse_key",
    "paths",
    "read_config_for_write",
    "run_diagnostics",
    "set_config_value",
    "update_config_values",
    "writable_keys",
    "write_config_data",
]
