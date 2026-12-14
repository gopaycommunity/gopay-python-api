import logging

from gopay import Payments
from tests.integration.assertions import assert_api_error, assert_payment_created

# Preauthorized payment whose preauthorization has already been captured
CAPTURED_PAYMENT_ID = 3192064499


class TestPreauthorization:
    def test_create_preauthorized_payment(
        self, payments: Payments, base_payment: dict, goid: str, gateway_url: str
    ):
        base_payment.update({"preauthorization": True})

        response = payments.create_payment(base_payment)
        logging.info(f"API Response: {response.json}")

        body = assert_payment_created(response, base_payment, goid, gateway_url)
        assert body["preauthorization"] == {"requested": True, "state": "REQUESTED"}

    def test_capture_authorization(self, payments: Payments):
        response = payments.capture_authorization(CAPTURED_PAYMENT_ID)
        logging.info(f"API Response: {response.json}")

        assert_api_error(response, 409, "PAYMENT_CAPTURE_DONE", 351)

    def test_capture_authorization_partial(self, payments: Payments):
        response = payments.capture_authorization_partial(
            CAPTURED_PAYMENT_ID,
            {"amount": 100, "items": [{"name": "Item01", "amount": 100, "count": 1}]},
        )
        logging.info(f"API Response: {response.json}")

        assert_api_error(response, 409, "PAYMENT_CAPTURE_DONE", 351)

    def test_void_authorization(self, payments: Payments):
        response = payments.void_authorization(CAPTURED_PAYMENT_ID)
        logging.info(f"API Response: {response.json}")

        assert_api_error(response, 409, "PAYMENT_AUTH_VOID_FAILED", 352)
