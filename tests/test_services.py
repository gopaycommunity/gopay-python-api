import logging
from datetime import datetime

import pytest

from gopay.enums import TokenScope
from gopay.http import AccessToken, Request, Response
from gopay.services import DefaultCache, default_logger


class TestServices:
    def test_logger(
        self,
        mock_request: Request,
        mock_response: Response,
        caplog: pytest.LogCaptureFixture,
    ):
        with caplog.at_level(logging.DEBUG):
            default_logger(mock_request, mock_response)

        assert [r.levelno for r in caplog.records] == [logging.DEBUG, logging.DEBUG]
        assert "GoPay HTTP Request" in caplog.records[0].getMessage()
        assert "/test" in caplog.records[0].getMessage()
        assert "GoPay HTTP Response" in caplog.records[1].getMessage()

    def test_cache(self):
        key = "test_key"
        token = AccessToken("test_token", datetime.now(), TokenScope.ALL)
        cache = DefaultCache()

        cache.set_token(key, token)

        loaded_token = cache.get_token(key)

        assert loaded_token is not None
        assert loaded_token.token == token.token
        assert loaded_token.last_updated == token.last_updated
        assert loaded_token.scope == token.scope
