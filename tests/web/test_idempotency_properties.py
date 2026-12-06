"""Stateful property-based tests for IdempotencyMiddleware (WEB-05, ADR 0021).

Uses a Hypothesis ``RuleBasedStateMachine`` with a deterministic virtual clock
and an independent ``OrderedDict`` reference model to verify:

* Replay fidelity (status code, response body, multi-valued ``Set-Cookie``
  headers, and a single non-stacking ``Idempotency-Replayed: true`` header).
* Safe-method (``GET``) and empty/missing key bypass.
* Non-2xx error responses (4xx/5xx) are never cached.
* Cache key isolation across ``(method, path, query, idempotency_key)``.
* LRU refresh on cache hits and strict LRU eviction order.
* Capacity invariant (``len(_store) <= max_entries``) at every step.
* Exact TTL boundary semantics (``now - stored_at < ttl_seconds`` replays;
  ``>= ttl_seconds`` expires and re-executes).
"""

from collections import OrderedDict
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI, Request, Response
from fastapi.testclient import TestClient
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, initialize, invariant, rule

from py_launch_blueprint.web import idempotency as idempotency_mod
from py_launch_blueprint.web.idempotency import (
    IDEMPOTENCY_HEADER,
    REPLAYED_HEADER,
    IdempotencyMiddleware,
    _CacheKey,
)

_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH"})


@dataclass(frozen=True, slots=True)
class _ModelEntry:
    stored_at: float
    status_code: int
    seq_id: int
    cookies: tuple[str, ...]


def _find_idempotency_middleware(app: FastAPI) -> IdempotencyMiddleware:
    layer: Any = app.middleware_stack
    while layer is not None:
        if isinstance(layer, IdempotencyMiddleware):
            return layer
        layer = getattr(layer, "app", None)
    raise AssertionError("IdempotencyMiddleware not found in middleware stack")


class IdempotencyStateMachine(RuleBasedStateMachine):
    """Model-based stateful test of IdempotencyMiddleware across time & eviction."""

    def __init__(self) -> None:
        super().__init__()
        self._mp: pytest.MonkeyPatch | None = None
        self._client_cm: TestClient | None = None
        self.client: TestClient | None = None
        self.middleware: IdempotencyMiddleware | None = None
        self.clock: float = 1000.0
        self.ttl_seconds: int = 10
        self.max_entries: int = 3
        self.executions: int = 0
        self.model: OrderedDict[_CacheKey, _ModelEntry] = OrderedDict()

    @initialize(
        ttl_seconds=st.integers(min_value=1, max_value=10),
        max_entries=st.integers(min_value=1, max_value=4),
    )
    def init_middleware(self, ttl_seconds: int, max_entries: int) -> None:
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self.clock = 1000.0
        self.executions = 0
        self.model = OrderedDict()

        # Patch only the module-local `time` attribute so anyio / TestClient /
        # Hypothesis internal monotonic clocks remain completely untouched.
        self._mp = pytest.MonkeyPatch()
        self._mp.setattr(
            idempotency_mod,
            "time",
            SimpleNamespace(monotonic=lambda: self.clock),
        )

        app = FastAPI()
        app.add_middleware(
            IdempotencyMiddleware,
            ttl_seconds=ttl_seconds,
            max_entries=max_entries,
        )

        def _handle(request: Request) -> Response:
            self.executions += 1
            seq = self.executions
            status_code = int(request.headers.get("x-test-status", "200"))
            response = Response(
                content=f"seq={seq}".encode(),
                status_code=status_code,
                media_type="text/plain",
            )
            response.set_cookie("a", str(seq))
            response.set_cookie("b", f"v{seq}")
            return response

        for route in ("/items", "/other"):
            app.add_api_route(
                route,
                _handle,
                methods=["GET", "POST", "PUT", "PATCH"],
            )

        self._client_cm = TestClient(app, raise_server_exceptions=False)
        self.client = self._client_cm.__enter__()
        self.middleware = _find_idempotency_middleware(app)

    def teardown(self) -> None:
        if self._client_cm is not None:
            self._client_cm.__exit__(None, None, None)
            self._client_cm = None
            self.client = None
        if self._mp is not None:
            self._mp.undo()
            self._mp = None

    @rule(
        method=st.sampled_from(["POST", "PUT", "PATCH", "GET"]),
        path=st.sampled_from(["/items", "/other"]),
        query=st.sampled_from(["", "a=1", "a=2"]),
        key=st.sampled_from(["k1", "k2", "k3", "k4", ""]),
        status_code=st.sampled_from([200, 201, 400, 500]),
    )
    def send_request(
        self,
        method: str,
        path: str,
        query: str,
        key: str,
        status_code: int,
    ) -> None:
        assert self.client is not None
        url = f"{path}?{query}" if query else path
        headers: dict[str, str] = {"x-test-status": str(status_code)}
        if key:
            headers[IDEMPOTENCY_HEADER] = key

        before_execs = self.executions
        response = self.client.request(method, url, headers=headers)

        # Safe methods or absent/empty Idempotency-Key always bypass caching.
        if not key or method not in _UNSAFE_METHODS:
            assert self.executions == before_execs + 1
            assert response.status_code == status_code
            assert response.text == f"seq={self.executions}"
            assert REPLAYED_HEADER not in response.headers
            return

        cache_key = _CacheKey(
            method=method,
            path=path,
            query=query,
            idempotency_key=key,
        )
        cached = self.model.get(cache_key)
        if cached is not None and self.clock - cached.stored_at < self.ttl_seconds:
            # Valid hit: replay without re-executing, refresh LRU position.
            self.model.move_to_end(cache_key)
            assert self.executions == before_execs
            assert response.status_code == cached.status_code
            assert response.text == f"seq={cached.seq_id}"
            assert response.headers.get_list(REPLAYED_HEADER) == ["true"]
            assert tuple(response.headers.get_list("set-cookie")) == cached.cookies
            return

        # Cache miss or expired entry: evict stale entry and execute fresh.
        if cached is not None:
            del self.model[cache_key]

        assert self.executions == before_execs + 1
        assert response.status_code == status_code
        assert response.text == f"seq={self.executions}"
        assert REPLAYED_HEADER not in response.headers

        if 200 <= status_code < 300:
            self.model[cache_key] = _ModelEntry(
                stored_at=self.clock,
                status_code=status_code,
                seq_id=self.executions,
                cookies=tuple(response.headers.get_list("set-cookie")),
            )
            while len(self.model) > self.max_entries:
                self.model.popitem(last=False)

    @rule(
        delta=st.floats(
            min_value=0.0,
            max_value=12.0,
            allow_nan=False,
            allow_infinity=False,
        )
    )
    def advance_clock(self, delta: float) -> None:
        self.clock += delta

    @rule()
    def advance_exact_ttl(self) -> None:
        """Jump by exactly ttl_seconds to probe the strict `<` expiry boundary."""
        self.clock += float(self.ttl_seconds)

    @invariant()
    def store_matches_reference_model_and_capacity_bound(self) -> None:
        assert self.middleware is not None
        store = self.middleware._store
        assert len(store) <= self.max_entries
        assert list(store.keys()) == list(self.model.keys())
        for key, expected in self.model.items():
            actual = store[key]
            assert actual.stored_at == expected.stored_at
            assert actual.status_code == expected.status_code
            assert actual.body == f"seq={expected.seq_id}".encode()


TestIdempotencyStateful = IdempotencyStateMachine.TestCase
TestIdempotencyStateful.settings = settings(
    max_examples=25,
    stateful_step_count=20,
    deadline=None,
)
