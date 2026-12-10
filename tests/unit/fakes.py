"""
Fake HTTP transport for offline unit tests.

`FakeTransport` replaces `requests.request` (the only HTTP call the SDK makes): it
records every request and answers with queued responses, so the whole client
(`gopay.payments`, `GoPay`, `ApiClient`) runs without network access.
"""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Optional, Union

import requests

GATEWAY_URL = "https://gw.sandbox.example.com/api"
TOKEN_PATH = "/oauth2/token"

CONFIG: dict[str, Any] = {
    "goid": 8123456789,
    "client_id": "test-client-id",
    "client_secret": "test-client-secret",
    "gateway_url": "https://gw.sandbox.example.com",
}


@dataclass
class RecordedRequest:
    """Arguments of one `requests.request` call."""

    method: str
    url: str
    headers: dict[str, str]
    auth: Optional[tuple[str, str]]
    data: Any
    json: Any
    params: Any
    timeout: Any


def make_response(
    status_code: int = 200,
    body: Union[dict[str, Any], bytes, None] = None,
) -> requests.Response:
    """Build a real `requests.Response` with a JSON (dict) or raw (bytes) body."""
    response = requests.Response()
    response.status_code = status_code
    if isinstance(body, bytes):
        response._content = body
    else:
        response._content = json.dumps(body if body is not None else {}).encode()
    return response


def token_response(token: str = "test-token") -> requests.Response:
    return make_response(200, {"access_token": token, "token_type": "bearer"})


Answer = Union[requests.Response, Exception]


@dataclass
class FakeTransport:
    """
    Stands in for `requests.request`. Token requests are answered from
    `token_answers` (a valid token by default), other requests from `answers`
    (`200 {}` by default). An `Exception` in a queue is raised instead.
    """

    requests: list[RecordedRequest] = field(default_factory=list)
    answers: deque[Answer] = field(default_factory=deque)
    token_answers: deque[Answer] = field(default_factory=deque)

    def queue(self, answer: Answer) -> None:
        self.answers.append(answer)

    def queue_token(self, answer: Answer) -> None:
        self.token_answers.append(answer)

    @property
    def token_requests(self) -> list[RecordedRequest]:
        return [r for r in self.requests if r.url.endswith(TOKEN_PATH)]

    @property
    def api_requests(self) -> list[RecordedRequest]:
        return [r for r in self.requests if not r.url.endswith(TOKEN_PATH)]

    @property
    def last(self) -> RecordedRequest:
        return self.api_requests[-1]

    def __call__(self, method: str, url: str, **kwargs: Any) -> requests.Response:
        self.requests.append(
            RecordedRequest(
                method=method,
                url=url,
                headers=dict(kwargs.get("headers") or {}),
                auth=kwargs.get("auth"),
                data=kwargs.get("data"),
                json=kwargs.get("json"),
                params=kwargs.get("params"),
                timeout=kwargs.get("timeout"),
            )
        )
        if url.endswith(TOKEN_PATH):
            answer = self.token_answers.popleft() if self.token_answers else None
            answer = answer if answer is not None else token_response()
        else:
            answer = self.answers.popleft() if self.answers else make_response()
        if isinstance(answer, Exception):
            raise answer
        return answer
