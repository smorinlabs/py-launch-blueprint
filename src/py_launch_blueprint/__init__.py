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

"""Public library facade for ``py_launch_blueprint`` (ADR 0020).

External Python callers import domain models, errors, ports, services, and
the :func:`create_core` / :func:`build_projects_service` factories from this
top-level package. Importing ``py_launch_blueprint`` requires only the base
``pydantic`` dependency and never imports ``cli``, ``web``, ``structlog``,
``requests``, or ``tomli_w``.
"""

from py_launch_blueprint.composition import (
    DEFAULT_TIMEOUT,
    Core,
    build_projects_service,
    create_core,
)
from py_launch_blueprint.core import (
    APP_NAME,
    ERROR_CODE_API,
    ERROR_CODE_AUTH,
    ERROR_CODE_CONFIG,
    ERROR_CODE_INTERRUPT,
    ERROR_CODE_PROJECT_NOT_FOUND,
    ERROR_CODE_UNEXPECTED,
    ERROR_CODE_WORKSPACE_NOT_FOUND,
    LOG_LEVELS,
    MIN_PYTHON,
    TOKEN_ENV_VAR,
    VERSION,
    APIError,
    AuthError,
    CheckStatus,
    Config,
    ConfigError,
    ConfigPath,
    ConfigValue,
    DiagnosticsBundle,
    DoctorCheck,
    DoctorReport,
    InMemoryProjectsRepository,
    LoggingSettings,
    OutputSettings,
    Project,
    ProjectList,
    ProjectNotFoundError,
    ProjectsRepository,
    ProjectsService,
    PyError,
    Settings,
    WorkspaceNotFoundError,
    allowed_values,
    build_bundle,
    coerce_value,
    get_config_dir,
    get_default_config_path,
    get_file_value,
    load_config,
    parse_key,
    run_diagnostics,
    set_config_value,
    update_config_values,
    writable_keys,
)

__version__: str = VERSION

__all__ = [
    "APP_NAME",
    "DEFAULT_TIMEOUT",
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
    "Core",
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
    "__version__",
    "allowed_values",
    "build_bundle",
    "build_projects_service",
    "coerce_value",
    "create_core",
    "get_config_dir",
    "get_default_config_path",
    "get_file_value",
    "load_config",
    "parse_key",
    "run_diagnostics",
    "set_config_value",
    "update_config_values",
    "writable_keys",
]
