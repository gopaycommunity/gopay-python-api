from __future__ import annotations

import base64
import logging
from typing import Any

import pytest

from gopay import Payments
from gopay.enums import Currency, QrCodeFormat
from tests.integration.assertions import (
    assert_api_error,
    assert_payment_created,
    assert_succeeded,
)
from tests.integration.payloads import new_base_payment

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@pytest.fixture(scope="class")
def qr_payment(payments: Payments, goid: str, gateway_url: str) -> dict[str, Any]:
    """One new payment shared by the QR tests of the class."""
    payment = new_base_payment()
    response = payments.create_payment(payment)
    logging.info(f"Created payment: {response.json}")
    return assert_payment_created(response, payment, goid, gateway_url)


def decode_qr_code(body: dict[str, Any]) -> bytes:
    """The base64 SPAYD QR code image (a CZK payment gets only the SPAYD code)."""
    return base64.b64decode(body["qr_code"]["spayd"], validate=True)


class TestQrPayment:
    def test_qr_payment(self, payments: Payments, qr_payment: dict[str, Any]):
        response = payments.get_qr_payment(qr_payment["id"])
        logging.info(f"QR payment response: {response.json}")

        assert_succeeded(response)
        body = response.json
        assert body["amount"] == qr_payment["amount"]
        assert body["currency"] == Currency.CZECH_CROWNS
        # The default format is PNG
        assert decode_qr_code(body).startswith(PNG_SIGNATURE)

        # Bank transfer details point to the payment
        recipient = body["recipient"]
        assert recipient["name"]
        local = recipient["bank_account"]["local"]
        assert local["account_number"]
        assert local["bank_code"]
        assert local["variable_symbol"] == str(qr_payment["id"])
        international = recipient["bank_account"]["international"]
        assert international["iban"].startswith("CZ")
        assert international["bic"]
        assert international["reference"] == str(qr_payment["id"])

    def test_qr_payment_png(self, payments: Payments, qr_payment: dict[str, Any]):
        response = payments.get_qr_payment(qr_payment["id"], format=QrCodeFormat.PNG)

        assert_succeeded(response)
        assert decode_qr_code(response.json).startswith(PNG_SIGNATURE)

    def test_qr_payment_svg(self, payments: Payments, qr_payment: dict[str, Any]):
        response = payments.get_qr_payment(qr_payment["id"], format=QrCodeFormat.SVG)

        assert_succeeded(response)
        assert decode_qr_code(response.json).lstrip().startswith(b"<svg")

    def test_qr_payment_not_found(self, payments: Payments):
        response = payments.get_qr_payment(1)

        assert_api_error(response, 404, "PAYMENT_NOT_FOUND", 304)
