"""
`gopay.payments()`: config conversion, validation, defaults and services.
"""

from datetime import datetime
from typing import Any, Optional

import pytest
from pydantic import ValidationError

import gopay
from gopay.enums import Language, TokenScope
from gopay.http import AccessToken, Request, Response
from gopay.models import DEFAULT_TIMEOUT
from gopay.services import AbstractCache, DefaultCache, default_logger
from tests.unit.fakes import CONFIG, GATEWAY_URL, FakeTransport


class RecordingCache(AbstractCache):
    def __init__(self) -> None:
        self.tokens: dict[str, AccessToken] = {}

    def get_token(self, key: str) -> Optional[AccessToken]:
        return self.tokens.get(key)

    def set_token(self, key: str, token: AccessToken) -> None:
        self.tokens[key] = token


class TestConfig:
    def test_defaults(self, transport: FakeTransport, config: dict[str, Any]):
        payments = gopay.payments(config)

        assert payments.gopay.config == {
            **CONFIG,
            "timeout": DEFAULT_TIMEOUT,
            "scope": TokenScope.ALL,
            "language": Language.CZECH,
            "custom_user_agent": None,
        }
        api_client = payments.gopay.api_client
        assert api_client.timeout == DEFAULT_TIMEOUT
        assert api_client.scope == TokenScope.ALL
        assert isinstance(api_client.cache, DefaultCache)
        assert api_client.logger is default_logger

    def test_full_config(self, transport: FakeTransport, config: dict[str, Any]):
        config.update(
            {
                "scope": TokenScope.CREATE_PAYMENT,
                "language": Language.ENGLISH,
                "timeout": 300,
                "custom_user_agent": "MyShop/1.0",
            }
        )

        payments = gopay.payments(config)

        assert payments.gopay.config["scope"] == TokenScope.CREATE_PAYMENT
        assert payments.gopay.config["language"] == Language.ENGLISH
        assert payments.gopay.config["custom_user_agent"] == "MyShop/1.0"
        assert payments.gopay.api_client.timeout == 300
        assert payments.gopay.api_client.scope == TokenScope.CREATE_PAYMENT
        assert transport.token_requests[0].data["scope"] == TokenScope.CREATE_PAYMENT
        assert transport.token_requests[0].timeout == 300

    def test_camelcase_keys(self, transport: FakeTransport):
        payments = gopay.payments(
            {
                "goid": CONFIG["goid"],
                "clientId": CONFIG["client_id"],
                "clientSecret": CONFIG["client_secret"],
                "gatewayUrl": CONFIG["gateway_url"],
                "customUserAgent": "MyShop/1.0",
            }
        )

        config = payments.gopay.config
        assert config["client_id"] == CONFIG["client_id"]
        assert config["client_secret"] == CONFIG["client_secret"]
        assert config["gateway_url"] == CONFIG["gateway_url"]
        assert config["custom_user_agent"] == "MyShop/1.0"
        assert transport.token_requests[0].auth == (
            CONFIG["client_id"],
            CONFIG["client_secret"],
        )

    def test_goid_string_is_converted(
        self, transport: FakeTransport, config: dict[str, Any]
    ):
        config["goid"] = str(config["goid"])

        payments = gopay.payments(config)

        assert payments.gopay.config["goid"] == CONFIG["goid"]

    @pytest.mark.parametrize(
        "key", ["goid", "client_id", "client_secret", "gateway_url"]
    )
    def test_missing_required_key(
        self, transport: FakeTransport, config: dict[str, Any], key: str
    ):
        del config[key]

        with pytest.raises(ValidationError, match=key):
            gopay.payments(config)

        assert transport.requests == []

    @pytest.mark.parametrize(
        ("key", "value"),
        [
            ("timeout", 0),
            ("timeout", -10),
            ("goid", "not-a-number"),
            ("scope", "unknown-scope"),
            ("language", "XX"),
            ("unknown_key", "value"),
        ],
    )
    def test_invalid_value(
        self, transport: FakeTransport, config: dict[str, Any], key: str, value: Any
    ):
        config[key] = value

        with pytest.raises(ValidationError, match=key):
            gopay.payments(config)

        assert transport.requests == []


class TestServices:
    def test_custom_logger(self, transport: FakeTransport, config: dict[str, Any]):
        logged: list[tuple[Request, Response]] = []

        payments = gopay.payments(
            config, {"logger": lambda req, res: logged.append((req, res))}
        )
        logged.clear()
        response = payments.get_status(1)

        [(request, logged_response)] = logged
        assert request.path == "/payments/payment/1"
        assert logged_response is response

    def test_custom_cache(self, transport: FakeTransport, config: dict[str, Any]):
        cache = RecordingCache()
        key = f"{CONFIG['client_id']}-{GATEWAY_URL}-{TokenScope.ALL}"
        cache.tokens[key] = AccessToken("cached-token", datetime.now(), TokenScope.ALL)

        payments = gopay.payments(config, {"cache": cache})
        payments.get_status(1)

        assert payments.gopay.api_client.cache is cache
        assert transport.token_requests == []
        assert transport.last.headers["Authorization"] == "Bearer cached-token"
