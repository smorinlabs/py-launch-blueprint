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

"""Transport-agnostic exception hierarchy and stable error codes.

Domain errors carry a stable ``error_code`` string (``PLBP###``) and an
optional actionable ``hint``. Transport-specific status mappings live in the
driving adapters (CLI process exit statuses and HTTP status codes; ADR 0020).
"""

__all__ = [
    "ERROR_CODE_API",
    "ERROR_CODE_AUTH",
    "ERROR_CODE_CONFIG",
    "ERROR_CODE_INTERRUPT",
    "ERROR_CODE_PROJECT_NOT_FOUND",
    "ERROR_CODE_UNEXPECTED",
    "ERROR_CODE_WORKSPACE_NOT_FOUND",
    "APIError",
    "AuthError",
    "ConfigError",
    "ProjectNotFoundError",
    "PyError",
    "WorkspaceNotFoundError",
]

#: Stable error-code strings. Append-only: scripts, logs, and issue reports
#: reference these. A new error class claims the next free number; numbers
#: are never reused or renumbered.
ERROR_CODE_UNEXPECTED = "PLBP000"
ERROR_CODE_CONFIG = "PLBP001"
ERROR_CODE_AUTH = "PLBP002"
ERROR_CODE_API = "PLBP003"
ERROR_CODE_INTERRUPT = "PLBP004"
ERROR_CODE_PROJECT_NOT_FOUND = "PLBP005"
ERROR_CODE_WORKSPACE_NOT_FOUND = "PLBP006"


class PyError(Exception):
    """Base class for all expected (handled) domain errors.

    Carries a stable ``error_code`` string and an optional ``hint`` — one
    actionable next step for callers or front-ends.
    """

    error_code: str = ERROR_CODE_API

    def __init__(self, message: str, *, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint


class ConfigError(PyError):
    """Configuration is missing or invalid."""

    error_code = ERROR_CODE_CONFIG


class AuthError(PyError):
    """Authentication/authorization failed (e.g. missing or rejected token)."""

    error_code = ERROR_CODE_AUTH


class APIError(PyError):
    """A remote API call failed."""

    error_code = ERROR_CODE_API


class ProjectNotFoundError(APIError):
    """A requested project does not exist upstream.

    A subclass of :class:`APIError` with its own stable ``error_code`` so
    callers and adapters can distinguish a missing resource from an upstream
    transport failure (HEX-12).
    """

    error_code = ERROR_CODE_PROJECT_NOT_FOUND


class WorkspaceNotFoundError(APIError):
    """A workspace name could not be resolved to a gid (HEX-12)."""

    error_code = ERROR_CODE_WORKSPACE_NOT_FOUND
