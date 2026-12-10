from typing import Any

import pytest

import gopay
from gopay.enums import ContentType, Language
from gopay.utils import DEFAULT_USER_AGENT, VERSION
from tests.unit.fakes import GATEWAY_URL, FakeTransport


class TestBaseUrl:
    @pytest.mark.parametrize(
        "gateway_url",
        [
            "https://gw.sandbox.example.com",
            "https://gw.sandbox.example.com/",
            "https://gw.sandbox.example.com/api",
            "https://gw.sandbox.example.com/api/",
            "https://gw.sandbox.example.com/some/other/path?query=1",
        ],
    )
    def test_base_url_ends_with_api(
        self, transport: FakeTransport, config: dict[str, Any], gateway_url: str
    ):
        config["gateway_url"] = gateway_url

        payments = gopay.payments(config)

        assert payments.gopay.base_url == GATEWAY_URL
        assert payments.gopay.api_client.gateway_url == GATEWAY_URL

    def test_request_url(self, transport: FakeTransport, config: dict[str, Any]):
        payments = gopay.payments(config)

        payments.gopay.call("GET", "/payments/payment/1")

        assert transport.last.url == GATEWAY_URL + "/payments/payment/1"

    def test_embedjs_url(self, transport: FakeTransport, config: dict[str, Any]):
        payments = gopay.payments(config)

        assert (
            payments.get_embedjs_url
            == "https://gw.sandbox.example.com/gp-gw/js/embed.js"
        )


class TestHeaders:
    def test_default_headers(self, transport: FakeTransport, config: dict[str, Any]):
        payments = gopay.payments(config)

        payments.gopay.call("GET", "/test")

        assert transport.last.headers == {
            "Accept": "application/json",
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept-Language": "cs-CZ",
            "Authorization": "Bearer test-token",
        }

    def test_default_user_agent_contains_version(self):
        assert DEFAULT_USER_AGENT == f"GoPay Python {VERSION}"

    def test_custom_user_agent(self, transport: FakeTransport, config: dict[str, Any]):
        config["custom_user_agent"] = "MyShop/1.0"
        payments = gopay.payments(config)

        payments.gopay.call("GET", "/test")

        assert transport.last.headers["User-Agent"] == "MyShop/1.0"

    @pytest.mark.parametrize(
        ("language", "accept_language"),
        [
            (Language.CZECH, "cs-CZ"),
            (Language.SLOVAK, "cs-CZ"),
            (Language.ENGLISH, "en-US"),
            (Language.GERMAN, "en-US"),
        ],
    )
    def test_accept_language(
        self,
        transport: FakeTransport,
        config: dict[str, Any],
        language: Language,
        accept_language: str,
    ):
        config["language"] = language
        payments = gopay.payments(config)

        payments.gopay.call("GET", "/test")

        assert transport.last.headers["Accept-Language"] == accept_language

    @pytest.mark.parametrize("content_type", [ContentType.JSON, ContentType.FORM])
    def test_content_type_header(
        self,
        transport: FakeTransport,
        config: dict[str, Any],
        content_type: ContentType,
    ):
        payments = gopay.payments(config)

        payments.gopay.call("POST", "/test", content_type, {"a": 1})

        assert transport.last.headers["Content-Type"] == content_type

    def test_no_content_type_header_without_body(
        self, transport: FakeTransport, config: dict[str, Any]
    ):
        payments = gopay.payments(config)

        payments.gopay.call("GET", "/test")

        assert "Content-Type" not in transport.last.headers
