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

"""The web logging *profile* (WEB-12) — policy over the shared pipeline.

Same engine as the CLI (``py_launch_blueprint.logging``), different policy:
level and format come from :class:`~py_launch_blueprint.web.settings.WebSettings`
env vars only (12-factor), the default is INFO + JSON lines (structured output
is the contract, not a TTY accident), and there is **no file sink** — a service
logs to stderr and the platform owns rotation and shipping.

OpenTelemetry trace correlation (``trace_id``/``span_id``) is injected here via
``extra_processors`` so neither ``core`` nor ``py_launch_blueprint.logging``
imports ``opentelemetry`` (ADR 0020).
"""

import importlib
import logging
from typing import Any

from structlog.typing import EventDict, WrappedLogger

from py_launch_blueprint.logging import LOG_LEVELS, LogFormat, configure_logging
from py_launch_blueprint.web.settings import WebSettings

__all__ = ["configure_web_logging"]

# Soft otel import, cached at module load (same dynamic-import rationale as
# web/telemetry.py: the `otel` extra is optional and ty must not see it).
try:
    _otel_trace: Any = importlib.import_module("opentelemetry.trace")
except ModuleNotFoundError:
    _otel_trace = None


def _add_trace_context(
    logger: WrappedLogger, method_name: str, event_dict: EventDict
) -> EventDict:
    """Stamp ``trace_id``/``span_id`` so web logs join with traces (WEB-10).

    No-op unless the ``otel`` extra is installed AND a span is recording.
    """
    if _otel_trace is None:
        return event_dict
    ctx = _otel_trace.get_current_span().get_span_context()
    if ctx.is_valid:
        event_dict["trace_id"] = format(ctx.trace_id, "032x")
        event_dict["span_id"] = format(ctx.span_id, "016x")
    return event_dict


def configure_web_logging(settings: WebSettings) -> None:
    """Configure the shared pipeline with the web policy and adopt uvicorn.

    Args:
        settings: Source of ``log_level``/``log_format``
            (``<APP_NAME>_WEB_LOG_LEVEL`` / ``_LOG_FORMAT`` env vars).

    Idempotent, like :func:`configure_logging` — safe under ``--reload`` and
    repeated app construction in tests.
    """
    configure_logging(
        level=LOG_LEVELS[settings.log_level],
        fmt=LogFormat(settings.log_format),
        extra_processors=(_add_trace_context,),
    )
    # uvicorn configures its own handlers before loading the app factory;
    # detach them so server lifecycle logs flow through the root structlog
    # handlers instead (foreign_pre_chain renders them like native events).
    for name in ("uvicorn", "uvicorn.error"):
        server_logger = logging.getLogger(name)
        server_logger.handlers.clear()
        server_logger.propagate = True
    # The plain-text access line is superseded by the structured
    # `http_request` event (which uvicorn's line could never carry:
    # request_id, route template, duration_ms).
    access_logger = logging.getLogger("uvicorn.access")
    access_logger.handlers.clear()
    access_logger.propagate = False
