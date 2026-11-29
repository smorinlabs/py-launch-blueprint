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

"""CLI process exit codes and domain-error mapping (ADR 0020).

Owned by ``cli`` (not ``core``) so the library stays transport-agnostic while
the CLI maps domain errors to stable, append-only POSIX exit codes.
"""

from enum import IntEnum

from py_launch_blueprint.core import APIError, AuthError, ConfigError, PyError

__all__ = ["ExitCode", "exit_code_for_error"]


class ExitCode(IntEnum):
    """Process exit codes (documented in EXAMPLECLI.md).

    Keep this table stable and append-only: scripts depend on the numbers.
    """

    SUCCESS = 0
    CONFIG = 1
    AUTH = 2
    API = 3
    IO = 4
    INTERRUPT = 5


def exit_code_for_error(exc: PyError) -> ExitCode:
    """Map a domain :class:`PyError` to its CLI process :class:`ExitCode`."""
    if isinstance(exc, ConfigError):
        return ExitCode.CONFIG
    if isinstance(exc, AuthError):
        return ExitCode.AUTH
    if isinstance(exc, APIError):
        return ExitCode.API
    return ExitCode.API
