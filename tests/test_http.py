from datetime import datetime, timedelta

import pytest

from gopay.enums import ContentType, TokenScope
from gopay.http import AccessToken, ApiClient, Request, Response
from gopay.services import DefaultCache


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
            pytest.param(
                0,
                False,
                marks=pytest.mark.xfail(
                    reason="Bug: status 0 (network error) is reported as success"
                ),
            ),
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


class TestApiClient:
    def test_api_client(self, client_id: str, client_secret: str, gateway_url: str):
        api_client = ApiClient(client_id, client_secret, gateway_url, TokenScope.ALL)
        assert isinstance(api_client.cache, DefaultCache)
        assert api_client.client == f"{client_id}-{gateway_url}-{TokenScope.ALL}"
        assert api_client.token is not None

    def test_send_request(
        self,
        goid: str,
        client_id: str,
        client_secret: str,
        gateway_url: str,
        base_payment: dict,
    ):
        base_payment.update({"target": {"type": "ACCOUNT", "goid": goid}})
        api_client = ApiClient(client_id, client_secret, gateway_url, TokenScope.ALL)
        request = Request(
            "POST",
            "/payments/payment",
            ContentType.JSON,
            headers={"User-Agent": "PyTest", "Accept": "application/json"},
            body=base_payment,
            basic_auth=False,
        )
        response = api_client.send_request(request)

        assert response.success
        assert response.json["state"] == "CREATED"

    def test_wrong_config(self):
        api_client = ApiClient(
            "wrong_id", "wrong_secret", "https://example.com/wrong", TokenScope.ALL
        )
        assert api_client.token is None
