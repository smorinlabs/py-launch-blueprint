"""Schemathesis contract fuzzing straight from the OpenAPI schema (WEB-50).

Generates property-based test cases for every documented operation and asserts:

1. No operation produces a 5xx server error (``not_a_server_error``).
2. Every non-2xx JSON / error response conforms to the RFC 9457 Problem Details
   envelope (``application/problem+json`` with ``type``, ``title``, and
   ``status`` matching the HTTP status code; WEB-01).

Marked ``slow`` (hypothesis generation), so the default ``pytest`` run skips
it; CI runs ``-m ""`` and ``just test-web`` includes it.
"""

import pytest
import schemathesis
from hypothesis import settings as hypothesis_settings
from schemathesis.checks import not_a_server_error

from py_launch_blueprint.web.app import create_app
from py_launch_blueprint.web.problems import PROBLEM_CONTENT_TYPE
from py_launch_blueprint.web.settings import WebSettings

schema = schemathesis.openapi.from_asgi(
    "/openapi.json", create_app(WebSettings.model_construct())
)


@schemathesis.check
def non_2xx_is_problem_details(ctx, response, case):
    """WEB-01: every error / non-2xx JSON response is RFC 9457 Problem Details."""
    del ctx
    if 200 <= response.status_code < 300:
        return None
    content_type = response.headers.get("content-type", [""])[0]
    media_type = content_type.split(";", 1)[0].strip().lower()
    if response.status_code < 400 and "json" not in media_type:
        return None
    if media_type != PROBLEM_CONTENT_TYPE:
        raise AssertionError(
            f"Expected {PROBLEM_CONTENT_TYPE!r} for HTTP {response.status_code} on "
            f"{case.operation.label}, got {content_type!r}"
        )
    payload = response.json()
    if not isinstance(payload, dict):
        raise AssertionError(
            f"Expected Problem Details JSON object, got {type(payload).__name__}"
        )
    if not isinstance(payload.get("type"), str) or not payload["type"]:
        raise AssertionError(f"Problem Details missing non-empty 'type': {payload!r}")
    if not isinstance(payload.get("title"), str) or not payload["title"]:
        raise AssertionError(f"Problem Details missing non-empty 'title': {payload!r}")
    if payload.get("status") != response.status_code:
        raise AssertionError(
            f"Problem Details 'status' ({payload.get('status')!r}) != "
            f"HTTP {response.status_code}: {payload!r}"
        )
    return None


@pytest.mark.slow
@schema.parametrize()
@hypothesis_settings(max_examples=10, deadline=None)
def test_no_server_errors(case):
    case.call_and_validate(
        checks=(not_a_server_error, non_2xx_is_problem_details),
    )
