"""
Client construction and raw calls against the GoPay sandbox.

Request building, config handling and token caching are covered offline by the unit
tests, these tests check that the sandbox accepts what the SDK sends.
"""

import gopay
from gopay.api import GoPay
from gopay.enums import ContentType, Language, TokenScope
from gopay.http import ApiClient, Request
from tests.integration.assertions import assert_payment_created


class TestClient:
    def test_payments_obtains_token(
        self, client_id: str, client_secret: str, goid: str, gateway_url: str
    ):
        payments = gopay.payments(
            {
                "client_id": client_id,
                "client_secret": client_secret,
                "goid": goid,
                "gateway_url": gateway_url,
            }
        )

        token = payments.gopay.api_client.token
        assert token is not None
        assert token.token
        assert not token.is_expired

    def test_wrong_credentials(self, gateway_url: str):
        api_client = ApiClient("wrong_id", "wrong_secret", gateway_url, TokenScope.ALL)

        assert api_client.token is None

    def test_gopay_call(
        self,
        client_id: str,
        client_secret: str,
        goid: str,
        gateway_url: str,
        base_payment: dict,
    ):
        base_payment.update({"target": {"type": "ACCOUNT", "goid": goid}})
        gopay_client = GoPay(
            {
                "client_id": client_id,
                "client_secret": client_secret,
                "goid": goid,
                "gateway_url": gateway_url,
                "scope": TokenScope.ALL,
                "language": Language.CZECH,
            }
        )

        response = gopay_client.call(
            "POST", "/payments/payment", ContentType.JSON, base_payment
        )

        assert_payment_created(response, base_payment, goid, gateway_url)

    def test_api_client_send_request(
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
        )

        response = api_client.send_request(request)

        assert_payment_created(response, base_payment, goid, gateway_url)
