import logging
from datetime import datetime, timedelta
from typing import Any

import pytest
import requests

from gopay.enums import ContentType, TokenScope
from gopay.http import AccessToken, ApiClient, Request, Response
from gopay.services import DefaultCache
from tests.unit.fakes import (
    GATEWAY_URL,
    TOKEN_PATH,
    FakeTransport,
    make_response,
    token_response,
)


class TestHttp:
    def test_request_defaults(self):
        request = Request("GET", "/test")

        assert request.content_type is None
        assert request.headers is None
        assert request.body is None
        assert request.params is None
        assert request.basic_auth is False

    @pytest.mark.parametrize(
        ("status_code", "success"),
        [
            (0, False),
            (200, True),
            (204, True),
            (399, True),
            (400, False),
            (500, False),
        ],
    )
    def test_response_success(self, status_code: int, success: bool):
        response = Response(b"", {}, status_code=status_code)

        assert response.success is success

    def test_response_has_succeed_is_deprecated(self):
        response = Response(b"", {}, status_code=200)

        with pytest.deprecated_call():
            assert response.has_succeed() is True

    def test_response_has_succeed_is_false_for_status_0(self):
        response = Response(b"", {}, status_code=0)

        with pytest.deprecated_call():
            assert response.has_succeed() is False

    def test_response_str_decodes_utf8(self):
        response = Response("Žluťoučký kůň".encode(), {}, status_code=200)

        assert str(response) == "Žluťoučký kůň"

    def test_response_str_falls_back_to_windows_1250(self):
        response = Response("Žluťoučký kůň".encode("windows-1250"), {}, 200)

        assert str(response) == "Žluťoučký kůň"

    def test_access_token_fresh(self):
        token = AccessToken("test_token", datetime.now(), TokenScope.ALL)

        assert not token.is_expired
        assert str(token) == "test_token"

    def test_access_token_expired_after_30_minutes(self):
        last_updated = datetime.now() - timedelta(minutes=31)
        token = AccessToken("test_token", last_updated, TokenScope.ALL)

        assert token.is_expired


def make_client(**kwargs: Any) -> ApiClient:
    return ApiClient(
        "client-id", "client-secret", GATEWAY_URL, TokenScope.ALL, **kwargs
    )


AUTH_ERRORS = {"errors": [{"error_code": 202, "error_name": "AUTH_WRONG_CREDENTIALS"}]}


class TestApiClientToken:
    def test_token_request(self, transport: FakeTransport):
        make_client(timeout=30)

        [request] = transport.token_requests
        assert request.method == "POST"
        assert request.url == GATEWAY_URL + TOKEN_PATH
        assert request.auth == ("client-id", "client-secret")
        assert request.data == {
            "grant_type": "client_credentials",
            "scope": TokenScope.ALL,
        }
        assert request.json is None
        assert "Authorization" not in request.headers
        assert request.timeout == 30

    def test_token_is_cached_under_client_key(self, transport: FakeTransport):
        api_client = make_client()

        key = f"client-id-{GATEWAY_URL}-{TokenScope.ALL}"
        assert api_client.client == key
        cached = api_client.cache.get_token(key)
        assert cached is not None
        assert cached.token == "test-token"
        assert cached.scope == TokenScope.ALL

    def test_cached_token_is_reused(self, transport: FakeTransport):
        api_client = make_client()

        api_client.send_request(Request("GET", "/first"))
        api_client.send_request(Request("GET", "/second"))

        assert len(transport.token_requests) == 1
        assert [r.headers["Authorization"] for r in transport.api_requests] == [
            "Bearer test-token",
            "Bearer test-token",
        ]

    def test_expired_token_is_renewed(self, transport: FakeTransport):
        api_client = make_client()
        expired = AccessToken("old-token", datetime.now() - timedelta(hours=1), "x")
        api_client.cache.set_token(api_client.client, expired)
        transport.queue_token(token_response("new-token"))

        api_client.send_request(Request("GET", "/test"))

        assert len(transport.token_requests) == 2
        assert transport.last.headers["Authorization"] == "Bearer new-token"

    def test_token_from_custom_cache_skips_token_request(
        self, transport: FakeTransport
    ):
        cache = DefaultCache()
        key = f"client-id-{GATEWAY_URL}-{TokenScope.ALL}"
        cache.set_token(key, AccessToken("cached-token", datetime.now(), "x"))

        api_client = make_client(cache=cache)
        api_client.send_request(Request("GET", "/test"))

        assert transport.token_requests == []
        assert transport.last.headers["Authorization"] == "Bearer cached-token"

    @pytest.mark.parametrize(
        "answer",
        [
            make_response(403, AUTH_ERRORS),
            make_response(200, {"token_type": "bearer"}),
            make_response(200, {"access_token": None}),
            make_response(200, {"access_token": ""}),
            make_response(200, {"access_token": 123}),
            make_response(200, b"not json"),
            make_response(200, b'["test-token"]'),
            requests.ConnectionError("connection refused"),
        ],
        ids=[
            "wrong-credentials",
            "missing-access-token",
            "null-access-token",
            "empty-access-token",
            "non-string-access-token",
            "invalid-json",
            "json-array",
            "network-error",
        ],
    )
    def test_failed_token_request(self, transport: FakeTransport, answer: Any):
        transport.queue_token(answer)

        api_client = make_client()

        assert api_client.cache.get_token(api_client.client) is None

    # A successful token response without a usable token is returned with status 0,
    # so it is never reported as a successful API call
    @pytest.mark.parametrize(
        ("answer", "status_code"),
        [
            (make_response(403, AUTH_ERRORS), 403),
            (make_response(500, b"Internal Server Error"), 500),
            (make_response(200, {"token_type": "bearer"}), 0),
            (make_response(200, {"access_token": None}), 0),
            (make_response(200, {"access_token": ""}), 0),
            (make_response(200, b"not json"), 0),
            (requests.ConnectionError("connection refused"), 0),
        ],
        ids=[
            "wrong-credentials",
            "server-error",
            "missing-access-token",
            "null-access-token",
            "empty-access-token",
            "invalid-json",
            "network-error",
        ],
    )
    def test_request_without_token_returns_token_response(
        self, transport: FakeTransport, answer: Any, status_code: int
    ):
        api_client = make_client()
        api_client.cache.set_token(
            api_client.client,
            AccessToken("old-token", datetime.now() - timedelta(hours=1), "x"),
        )
        transport.queue_token(answer)
        logged: list[Request] = []
        api_client.logger = lambda req, res: logged.append(req)

        response = api_client.send_request(Request("GET", "/test"))

        assert transport.api_requests == []
        cached = api_client.cache.get_token(api_client.client)
        assert cached is not None and cached.token == "old-token"  # not replaced
        assert response.status_code == status_code
        assert not response.success
        if isinstance(answer, requests.Response):
            assert response.raw_body == answer.content
        assert [r.path for r in logged] == [TOKEN_PATH]

    def test_failed_token_is_requested_again(self, transport: FakeTransport):
        transport.queue_token(make_response(500))
        api_client = make_client()

        assert api_client.token is not None
        assert len(transport.token_requests) == 2


class TestApiClientSendRequest:
    def test_json_body(self, transport: FakeTransport):
        api_client = make_client(timeout=42)

        api_client.send_request(
            Request(
                "POST",
                "/payments/payment",
                ContentType.JSON,
                headers={"Accept": "application/json"},
                body={"amount": 100},
                params={"x": "y"},
            )
        )

        request = transport.last
        assert request.method == "POST"
        assert request.url == GATEWAY_URL + "/payments/payment"
        assert request.json == {"amount": 100}
        assert request.data is None
        assert request.params == {"x": "y"}
        assert request.auth is None
        assert request.timeout == 42
        assert request.headers == {
            "Accept": "application/json",
            "Authorization": "Bearer test-token",
        }

    def test_form_body(self, transport: FakeTransport):
        api_client = make_client()

        api_client.send_request(
            Request("POST", "/refund", ContentType.FORM, body={"amount": 100})
        )

        assert transport.last.data == {"amount": 100}
        assert transport.last.json is None

    def test_no_content_type_sends_no_body(self, transport: FakeTransport):
        api_client = make_client()

        api_client.send_request(Request("POST", "/void", body={"ignored": True}))

        assert transport.last.data is None
        assert transport.last.json is None

    def test_json_response(self, transport: FakeTransport):
        transport.queue(make_response(200, {"id": 1, "state": "CREATED"}))
        api_client = make_client()

        response = api_client.send_request(Request("GET", "/test"))

        assert response.status_code == 200
        assert response.success
        assert response.json == {"id": 1, "state": "CREATED"}
        assert response.raw_body == b'{"id": 1, "state": "CREATED"}'

    def test_error_response(self, transport: FakeTransport):
        errors = {"errors": [{"error_code": 111, "error_name": "INVALID"}]}
        transport.queue(make_response(409, errors))
        api_client = make_client()

        response = api_client.send_request(Request("GET", "/test"))

        assert response.status_code == 409
        assert not response.success
        assert response.json == errors

    def test_json_array_response(self, transport: FakeTransport):
        transport.queue(make_response(200, b'[{"id": 1}, {"id": 2}]'))
        api_client = make_client()

        response = api_client.send_request(Request("GET", "/refunds"))

        assert response.success
        assert response.json == [{"id": 1}, {"id": 2}]

    def test_non_json_response(self, transport: FakeTransport):
        transport.queue(make_response(200, b"a;b;c\n1;2;3\n"))
        api_client = make_client()

        response = api_client.send_request(Request("GET", "/statement"))

        assert response.success
        assert response.json == {}
        assert response.raw_body == b"a;b;c\n1;2;3\n"

    @pytest.mark.parametrize(
        "error",
        [
            requests.ConnectionError("connection refused"),
            requests.Timeout("timed out"),
            requests.exceptions.SSLError("bad certificate"),
        ],
        ids=["connection", "timeout", "ssl"],
    )
    def test_network_error_does_not_raise(
        self, transport: FakeTransport, error: Exception
    ):
        api_client = make_client()
        transport.queue(error)

        response = api_client.send_request(Request("GET", "/test"))

        assert response.status_code == 0
        assert not response.success
        assert response.raw_body == b""
        assert response.json == {}

    def test_logger_receives_request_and_response(self, transport: FakeTransport):
        logged: list[tuple[Request, Response]] = []
        api_client = make_client(logger=lambda req, res: logged.append((req, res)))
        logged.clear()
        request = Request("GET", "/test", headers={"Accept": "application/json"})

        response = api_client.send_request(request)

        [(logged_request, logged_response)] = logged
        assert logged_request.method == "GET"
        assert logged_request.path == "/test"
        assert logged_request.headers == {
            "Accept": "application/json",
            "Authorization": "Bearer ***",
        }
        assert logged_response is response

    def test_request_headers_are_not_modified(self, transport: FakeTransport):
        api_client = make_client()
        headers = {"Accept": "application/json"}

        api_client.send_request(Request("GET", "/test", headers=headers))

        assert headers == {"Accept": "application/json"}
        assert transport.last.headers["Authorization"] == "Bearer test-token"

    def test_token_request_is_logged_once(self, transport: FakeTransport):
        logged: list[Request] = []

        make_client(logger=lambda req, res: logged.append(req))

        assert [r.path for r in logged] == [TOKEN_PATH]

    def test_logged_token_response_is_redacted(self, transport: FakeTransport):
        logged: list[tuple[Request, Response]] = []

        api_client = make_client(logger=lambda req, res: logged.append((req, res)))

        [(request, response)] = logged
        assert request.headers is None
        assert response.status_code == 200
        assert response.json == {"access_token": "***", "token_type": "bearer"}
        assert b"test-token" not in response.raw_body
        assert b'"access_token": "***"' in response.raw_body
        # the token itself is used unchanged
        assert str(api_client.token) == "test-token"

    def test_logged_token_error_response_is_unchanged(self, transport: FakeTransport):
        answer = make_response(403, AUTH_ERRORS)
        transport.queue_token(answer)
        logged: list[Response] = []

        make_client(logger=lambda req, res: logged.append(res))

        assert logged[0].json == AUTH_ERRORS
        assert logged[0].raw_body == answer.content

    @pytest.mark.parametrize(
        "body",
        [b"access_token=test-token", b'["test-token"]'],
        ids=["not-json", "json-array"],
    )
    def test_logged_token_body_that_is_not_an_object_is_redacted(
        self, transport: FakeTransport, body: bytes
    ):
        answer = make_response(200, body)
        transport.queue_token(answer)
        logged: list[Response] = []

        make_client(logger=lambda req, res: logged.append(res))

        assert logged[0].raw_body == b"***"
        # the original body is not modified
        assert answer.content == body

    def test_default_logger_does_not_log_token(
        self, transport: FakeTransport, caplog: pytest.LogCaptureFixture
    ):
        with caplog.at_level(logging.DEBUG):
            api_client = make_client()
            api_client.send_request(Request("GET", "/test"))

        assert "test-token" not in caplog.text
        assert "Bearer ***" in caplog.text
        assert "client-secret" not in caplog.text
