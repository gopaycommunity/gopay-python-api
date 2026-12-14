import logging
from typing import Any

from gopay import Payments
from tests.integration.assertions import (
    assert_api_error,
    assert_payment_created,
    assert_succeeded,
)

# Paid by card and fully refunded
REFUNDED_PAYMENT_ID = 3178283550


class TestPayments:
    def test_create_payment(
        self, payments: Payments, base_payment: dict, goid: str, gateway_url: str
    ):
        response = payments.create_payment(base_payment)
        logging.info(f"API Response: {response.json}")

        assert_payment_created(response, base_payment, goid, gateway_url)

    def test_refund_payment(self, payments: Payments):
        response = payments.refund_payment(REFUNDED_PAYMENT_ID, 1900)
        logging.info(f"API Response: {response.json}")

        assert_api_error(response, 409, "PAYMENT_REFUND_NOT_SUPPORTED", 331)

    def test_payment_status(self, payments: Payments, goid: str):
        response = payments.get_status(REFUNDED_PAYMENT_ID)
        logging.info(f"API Response: {response.json}")

        assert_succeeded(response)
        body = response.json
        assert body["id"] == REFUNDED_PAYMENT_ID
        assert body["state"] == "REFUNDED"
        assert body["payment_instrument"] == "PAYMENT_CARD"
        assert body["amount"] == 100
        assert body["currency"] == "CZK"
        assert body["target"] == {"type": "ACCOUNT", "goid": int(goid)}

    def test_history_refunds(self, payments: Payments):
        response = payments.get_history_of_refunds(REFUNDED_PAYMENT_ID)
        logging.info(response.json)

        assert_succeeded(response)
        # The API answers with a JSON array, although `Response.json` is typed as a dict
        refunds: Any = response.json
        assert isinstance(refunds, list)
        for refund in refunds:
            assert isinstance(refund["id"], int)
            assert refund["currency"] == "CZK"
            assert refund["date_requested"]
        # The payment (100 CZK) was refunded in full by one successful refund
        successful = [r for r in refunds if r["state"] == "SUCCESS"]
        assert [r["amount"] for r in successful] == [100]
