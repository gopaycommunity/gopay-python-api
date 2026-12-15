import logging

from gopay import Payments
from gopay.enums import PaymentInstrument
from tests.integration.assertions import assert_payment_created, assert_succeeded

# Card that has been deleted (deleting it again still answers 204)
DELETED_CARD_ID = 3011480505
# Active card saved by sandbox payment 3313927591 (paid with `request_card_token`),
# never delete it. The card expires 03/2028, then save a new one: create a payment
# with `request_card_token: True`, pay it in the gateway with a test card, take
# `payer.card_id` from its status and `card_token` from `get_card_details`.
ACTIVE_CARD_ID = 5486504124
ACTIVE_CARD_TOKEN = "Mt/l/2RRLIgYX21379lFfiK22tpE5HuDm60kOLHcNN3s1cGB0cAwRadj9pBhVIfSeskfSZA0rHT6Jh9f+/aVWncsyqizekwMkc8JjQYCXHRT6udOTqrYxiU05vH7X0gx1dJzNMwgh25mHRGME963ZA=="  # noqa: E501


class TestCards:
    def test_create_payment_with_card_token_request(
        self, payments: Payments, base_payment: dict, goid: str, gateway_url: str
    ):
        base_payment["payer"].update(
            {
                "allowed_payment_instruments": [PaymentInstrument.PAYMENT_CARD],
                "request_card_token": True,
            }
        )

        response = payments.create_payment(base_payment)
        logging.info(f"API Response: {response.json}")

        assert_payment_created(response, base_payment, goid, gateway_url)

    def test_create_payment_with_card_token(
        self, payments: Payments, base_payment: dict, goid: str, gateway_url: str
    ):
        base_payment["payer"].update(
            {
                "allowed_payment_instruments": [PaymentInstrument.PAYMENT_CARD],
                "allowed_card_token": ACTIVE_CARD_TOKEN,
            }
        )

        response = payments.create_payment(base_payment)
        logging.info(f"API Response: {response.json}")

        assert_payment_created(response, base_payment, goid, gateway_url)

    def test_active_card(self, payments: Payments):
        response = payments.get_card_details(ACTIVE_CARD_ID)
        logging.info(response.json)

        assert_succeeded(response)
        assert response.json["card_id"] == ACTIVE_CARD_ID
        assert response.json["status"] == "ACTIVE"
        assert response.json["card_token"] == ACTIVE_CARD_TOKEN
        assert response.json["card_number"].endswith("0006")

    def test_deleted_card(self, payments: Payments):
        response = payments.get_card_details(DELETED_CARD_ID)
        logging.info(response.json)

        assert_succeeded(response)
        assert response.json == {"card_id": DELETED_CARD_ID, "status": "DELETED"}

    def test_delete_card(self, payments: Payments):
        response = payments.delete_card(DELETED_CARD_ID)

        assert_succeeded(response, status_code=204)
        assert response.raw_body == b""
