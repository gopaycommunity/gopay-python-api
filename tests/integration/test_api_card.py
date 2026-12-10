import logging

import pytest

from gopay import Payments
from gopay.enums import PaymentInstrument
from tests.integration.assertions import assert_payment_created, assert_succeeded

# Card that has been deleted (deleting it again still answers 204)
DELETED_CARD_ID = 3011480505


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

    @pytest.mark.skip(reason="Card token not valid in current sandbox environment")
    def test_create_payment_with_card_token(
        self, payments: Payments, base_payment: dict, goid: str, gateway_url: str
    ):
        base_payment["payer"].update(
            {
                "allowed_payment_instruments": [PaymentInstrument.PAYMENT_CARD],
                "allowed_card_token": "X5GMEJIPGhRuIBm/Q5G+D6m0WYnjN70YoLFZhN61UeSu9U0TRrrx0T1Xxvqp2dUEwqBjy62stJFLzkMoRxfeoOfetEnJqotVYntw9BFEp3mbYwkTN7XsAU36MbMkYplwsPmXBeQD9XCYUfjXmn16WQ==",  # noqa: E501
            }
        )

        response = payments.create_payment(base_payment)
        logging.info(f"API Response: {response.json}")

        assert_payment_created(response, base_payment, goid, gateway_url)

    @pytest.mark.skip(reason="Card ID not found in current sandbox environment")
    def test_active_card(self, payments: Payments):
        card_id = 3011475940
        response = payments.get_card_details(card_id)
        logging.info(response.json)

        assert_succeeded(response)
        assert response.json["card_id"] == card_id
        assert response.json["status"] == "ACTIVE"

    def test_deleted_card(self, payments: Payments):
        response = payments.get_card_details(DELETED_CARD_ID)
        logging.info(response.json)

        assert_succeeded(response)
        assert response.json == {"card_id": DELETED_CARD_ID, "status": "DELETED"}

    def test_delete_card(self, payments: Payments):
        response = payments.delete_card(DELETED_CARD_ID)

        assert_succeeded(response, status_code=204)
        assert response.raw_body == b""
