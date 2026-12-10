import logging

from gopay import Payments
from gopay.enums import Recurrence
from tests.integration.assertions import assert_api_error, assert_payment_created

# Recurrent payments whose recurrence has been stopped
STOPPED_RECURRENCE_PAYMENT_ID = 3252157272
STOPPED_ON_DEMAND_PAYMENT_ID = 3310523762


class TestRecurrence:
    def test_create_auto_recurrent_payment(
        self, payments: Payments, base_payment: dict, goid: str, gateway_url: str
    ):
        base_payment.update(
            {
                "recurrence": {
                    "recurrence_cycle": Recurrence.WEEKLY,
                    "recurrence_period": 1,
                    "recurrence_date_to": "2099-12-31",
                }
            }
        )

        response = payments.create_payment(base_payment)
        logging.info(f"API Response: {response.json}")

        body = assert_payment_created(response, base_payment, goid, gateway_url)
        assert body["recurrence"] == {
            "recurrence_cycle": Recurrence.WEEKLY,
            "recurrence_period": 1,
            "recurrence_date_to": "2099-12-31",
            "recurrence_state": "REQUESTED",
        }

    def test_create_ondemand_recurrent_payment(
        self, payments: Payments, base_payment: dict, goid: str, gateway_url: str
    ):
        base_payment.update(
            {
                "recurrence": {
                    "recurrence_cycle": Recurrence.ON_DEMAND,
                    "recurrence_date_to": "2099-12-31",
                }
            }
        )

        response = payments.create_payment(base_payment)
        logging.info(f"API Response: {response.json}")

        body = assert_payment_created(response, base_payment, goid, gateway_url)
        assert body["recurrence"] == {
            "recurrence_cycle": Recurrence.ON_DEMAND,
            "recurrence_date_to": "2099-12-31",
            "recurrence_state": "REQUESTED",
        }

    def test_void_recurrence(self, payments: Payments):
        response = payments.void_recurrence(STOPPED_RECURRENCE_PAYMENT_ID)
        logging.info(f"API Response: {response.json}")

        assert_api_error(response, 409, "PAYMENT_RECURRENCE_STOPPED", 342)

    def test_create_next_ondemand_payment(self, payments: Payments):
        next_payment = {
            "amount": "4000",
            "currency": "CZK",
            "order_number": "OnDemand6789",
            "order_description": "OnDemand6789Description",
            "items": [
                {"name": "item01", "amount": "2000", "count": "1"},
            ],
        }

        response = payments.create_recurrence(
            STOPPED_ON_DEMAND_PAYMENT_ID, next_payment
        )
        logging.info(f"API Response: {response.json}")

        assert_api_error(response, 409, "PAYMENT_RECURRENCE_STOPPED", 342)
