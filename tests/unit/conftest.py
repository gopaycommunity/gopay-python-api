"""
Fixtures for offline unit tests, see `fakes.FakeTransport`.
"""

from __future__ import annotations

from typing import Any

import pytest
import requests

import gopay
from gopay.http import Request, Response
from gopay.payments import Payments
from tests.unit.fakes import CONFIG, FakeTransport


# autouse: no unit test can reach the network, even if it does not ask for `transport`
@pytest.fixture(autouse=True)
def transport(monkeypatch: pytest.MonkeyPatch) -> FakeTransport:
    fake = FakeTransport()
    monkeypatch.setattr(requests, "request", fake)
    return fake


@pytest.fixture
def config() -> dict[str, Any]:
    return dict(CONFIG)


@pytest.fixture
def payments(transport: FakeTransport, config: dict[str, Any]) -> Payments:
    return gopay.payments(config)


@pytest.fixture
def mock_request() -> Request:
    return Request(method="test", path="/test")


@pytest.fixture
def mock_response() -> Response:
    return Response(raw_body=b"test", json={}, status_code=0)
