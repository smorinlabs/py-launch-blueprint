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

"""Shared structured-logging pipeline for driving adapters (CLI and web).

Lives outside ``core`` (ADR 0020) so library consumers never pull ``structlog``
or global root-logger configuration. ``core`` emits through stdlib
``logging.getLogger(__name__)`` with a ``NullHandler``; this pipeline attaches
``structlog.stdlib.ProcessorFormatter`` (with ``ExtraAdder``) so stdlib logs
from ``core`` and foreign libraries flow through the same structured sinks.

Requires the ``logging`` extra (included automatically by ``cli`` and ``web``).
Optional OpenTelemetry trace correlation is injected by ``web/logging.py`` via
``extra_processors`` so neither ``core`` nor this module imports
``opentelemetry``.
"""

import logging
import sys
from collections.abc import Sequence
from enum import StrEnum
from logging.handlers import RotatingFileHandler
from pathlib import Path

try:
    import structlog
    from structlog.contextvars import bind_contextvars, clear_contextvars
    from structlog.typing import EventDict, Processor, WrappedLogger
except ModuleNotFoundError as exc:
    if exc.name and exc.name.split(".")[0] == "structlog":
        raise ModuleNotFoundError(
            "the structured logging pipeline requires the 'logging' extra: "
            "pip install 'py-launch-blueprint[logging]' "
            "(or 'py-launch-blueprint[cli]' / 'py-launch-blueprint[web]')"
        ) from exc
    raise

from py_launch_blueprint.core import APP_NAME, LOG_LEVELS

# Marker attribute stamped on the handlers we install, so teardown only removes
# our own (not a host process's or pytest's). Derived from the single APP_NAME
# source — an internal, non-greppable flag that tracks a rename automatically.
_OWNED_FLAG = f"_{APP_NAME}_owned"

__all__ = [
    "LOG_LEVELS",
    "REDACTED",
    "ROTATE_BACKUP_COUNT",
    "ROTATE_MAX_BYTES",
    "SENSITIVE_KEY_PARTS",
    "LogFormat",
    "bind_contextvars",
    "clear_contextvars",
    "configure_logging",
    "get_logger",
]

#: File sink rotation policy (R11.3): 10 MB per file, 5 backups.
ROTATE_MAX_BYTES = 10 * 1024 * 1024
ROTATE_BACKUP_COUNT = 5

#: Replacement value for redacted event keys.
REDACTED = "[REDACTED]"

#: Key-name fragments that mark a value as sensitive. Redaction is key-based
#: and lives in the processor chain so EVERY sink inherits it — call sites
#: never have to remember (the logging analog of ADR-12's redact-at-collection).
SENSITIVE_KEY_PARTS: tuple[str, ...] = (
    "token",
    "password",
    "secret",
    "authorization",
    "api_key",
    "apikey",
    "credential",
    "cookie",
)


class LogFormat(StrEnum):
    """How console log lines are rendered."""

    AUTO = "auto"
    CONSOLE = "console"
    JSON = "json"


def _resolve_format(fmt: LogFormat) -> LogFormat:
    """Resolve ``AUTO`` to console on a TTY, JSON otherwise."""
    if fmt is not LogFormat.AUTO:
        return fmt
    return LogFormat.CONSOLE if sys.stderr.isatty() else LogFormat.JSON


def _redact_sensitive(
    logger: WrappedLogger, method_name: str, event_dict: EventDict
) -> EventDict:
    """Mask values whose key looks secret-bearing (see SENSITIVE_KEY_PARTS)."""
    for key in event_dict:
        lowered = key.lower()
        if any(part in lowered for part in SENSITIVE_KEY_PARTS):
            event_dict[key] = REDACTED
    return event_dict


def _shared_processors(
    extra_processors: Sequence[Processor] = (),
) -> list[Processor]:
    return [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        *extra_processors,
        structlog.processors.StackInfoRenderer(),
        # Render exc_info into the event so tracebacks survive JSON output
        # (ConsoleRenderer formats the resulting "exception" field; without
        # this, JSONRenderer emits a bare `"exc_info": true` and the
        # traceback is lost from exactly the logs meant for machines).
        structlog.processors.format_exc_info,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        # Last, so it also sees keys merged from contextvars and extra processors.
        _redact_sensitive,
    ]


def configure_logging(
    level: int = logging.WARNING,
    fmt: LogFormat = LogFormat.AUTO,
    file_path: Path | None = None,
    file_level: int = logging.DEBUG,
    file_format: str = "text",
    *,
    extra_processors: Sequence[Processor] = (),
) -> None:
    """Configure the console sink and (optionally) the rotating file sink.

    Args:
        level: Console (stderr) level — default WARNING, ``-v`` INFO,
            ``-vv`` DEBUG, ``-q`` ERROR, ``--log-level`` explicit.
        fmt: Console render mode; ``AUTO`` picks console vs JSON from the TTY.
        file_path: Enables the file sink when set (R11.1). The parent
            directory is created (0700) if needed.
        file_level: File sink level, independent of the console (R11.4).
        file_format: ``"json"`` for JSONL or ``"text"`` for the file (R11.5).
        extra_processors: Optional adapter-supplied structlog processors
            (e.g. OpenTelemetry trace-context stamping injected by ``web``).

    Idempotent: reconfiguring replaces previous handlers (safe in tests and
    repeated invocations).
    """
    shared = _shared_processors(extra_processors)
    foreign_chain: list[Processor] = [structlog.stdlib.ExtraAdder(), *shared]

    structlog.configure(
        processors=[*shared, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=False,  # stays reconfigurable
    )

    resolved = _resolve_format(fmt)
    console_renderer: Processor
    if resolved is LogFormat.JSON:
        # default=str: a non-JSON-native value (Path, datetime, model) must
        # degrade to its string form, never raise and drop the log line.
        console_renderer = structlog.processors.JSONRenderer(default=str)
    else:
        console_renderer = structlog.dev.ConsoleRenderer(colors=sys.stderr.isatty())

    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(level)
    console_handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            processors=[
                structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                console_renderer,
            ],
            foreign_pre_chain=foreign_chain,
        )
    )

    root = logging.getLogger()
    # Only remove handlers WE installed: closing foreign handlers would
    # break a host process (or pytest's caplog) that embeds this CLI.
    for handler in root.handlers[:]:
        if getattr(handler, _OWNED_FLAG, False):
            root.removeHandler(handler)
            handler.close()
    setattr(console_handler, _OWNED_FLAG, True)
    root.addHandler(console_handler)
    floor = level

    if file_path is not None:
        file_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        file_renderer: Processor
        if file_format == "json":
            file_renderer = structlog.processors.JSONRenderer(default=str)
        else:
            file_renderer = structlog.dev.ConsoleRenderer(colors=False)
        file_handler = RotatingFileHandler(
            file_path,
            maxBytes=ROTATE_MAX_BYTES,
            backupCount=ROTATE_BACKUP_COUNT,
            encoding="utf-8",
        )
        file_handler.setLevel(file_level)
        file_handler.setFormatter(
            structlog.stdlib.ProcessorFormatter(
                processors=[
                    structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                    file_renderer,
                ],
                foreign_pre_chain=foreign_chain,
            )
        )
        setattr(file_handler, _OWNED_FLAG, True)
        root.addHandler(file_handler)
        floor = min(level, file_level)

    # R11.6: the logger floor is the most verbose sink; handlers filter.
    root.setLevel(floor)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger (configure first)."""
    return structlog.get_logger(name)
