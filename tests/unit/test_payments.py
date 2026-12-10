"""
Every `Payments` method sends the documented HTTP method, path, content type and body.
"""

from typing import Any, Callable, Optional

import pytest

from gopay.enums import ContentType, Currency, Language, QrCodeFormat
from gopay.payments import Payments
from tests.unit.fakes import GATEWAY_URL, FakeTransport, make_response

BODY = {"amount": 100, "currency": "CZK"}


@pytest.mark.parametrize(
    ("call", "method", "path", "content_type", "json", "data", "params"),
    [
        pytest.param(
            lambda p: p.get_status(3000000001),
            "GET", "/payments/payment/3000000001", None, None, None, None,
            id="get_status",
        ),
        pytest.param(
            lambda p: p.get_qr_payment(3000000001),
            "GET", "/payments/payment/3000000001/qr-payment", None, None, None, None,
            id="get_qr_payment",
        ),
        pytest.param(
            lambda p: p.get_qr_payment(3000000001, format=QrCodeFormat.SVG),
            "GET", "/payments/payment/3000000001/qr-payment", None, None, None,
            {"format": QrCodeFormat.SVG},
            id="get_qr_payment-format",
        ),
        pytest.param(
            lambda p: p.refund_payment(3000000001, 1900),
            "POST", "/payments/payment/3000000001/refund", ContentType.FORM,
            None, {"amount": 1900}, None,
            id="refund_payment",
        ),
        pytest.param(
            lambda p: p.create_recurrence(3000000001, BODY),
            "POST", "/payments/payment/3000000001/create-recurrence",
            ContentType.JSON, BODY, None, None,
            id="create_recurrence",
        ),
        pytest.param(
            lambda p: p.void_recurrence(3000000001),
            "POST", "/payments/payment/3000000001/void-recurrence",
            None, None, None, None,
            id="void_recurrence",
        ),
        pytest.param(
            lambda p: p.capture_authorization(3000000001),
            "POST", "/payments/payment/3000000001/capture", None, None, None, None,
            id="capture_authorization",
        ),
        pytest.param(
            lambda p: p.capture_authorization_partial(3000000001, BODY),
            "POST", "/payments/payment/3000000001/capture", ContentType.JSON,
            BODY, None, None,
            id="capture_authorization_partial",
        ),
        pytest.param(
            lambda p: p.void_authorization(3000000001),
            "POST", "/payments/payment/3000000001/void-authorization",
            None, None, None, None,
            id="void_authorization",
        ),
        pytest.param(
            lambda p: p.get_card_details(3011480505),
            "GET", "/payments/cards/3011480505", None, None, None, None,
            id="get_card_details",
        ),
        pytest.param(
            lambda p: p.delete_card(3011480505),
            "DELETE", "/payments/cards/3011480505", None, None, None, None,
            id="delete_card",
        ),
        pytest.param(
            lambda p: p.get_payment_instruments(8123456789, Currency.CZECH_CROWNS),
            "GET", "/eshops/eshop/8123456789/payment-instruments/CZK",
            None, None, None, None,
            id="get_payment_instruments",
        ),
        pytest.param(
            lambda p: p.get_payment_instruments_all(8123456789),
            "GET", "/eshops/eshop/8123456789/payment-instruments",
            None, None, None, None,
            id="get_payment_instruments_all",
        ),
        pytest.param(
            lambda p: p.get_account_statement(BODY),
            "POST", "/accounts/account-statement", ContentType.JSON,
            BODY, None, None,
            id="get_account_statement",
        ),
        pytest.param(
            lambda p: p.refund_payment_eet(3000000001, BODY),
            "POST", "/payments/payment/3000000001/refund", ContentType.JSON,
            BODY, None, None,
            id="refund_payment_eet",
        ),
        pytest.param(
            lambda p: p.get_history_of_refunds(3000000001),
            "GET", "/payments/payment/3000000001/refunds", None, None, None, None,
            id="get_history_of_refunds",
        ),
        pytest.param(
            lambda p: p.get_eet_receipt_by_payment_id(3000000001),
            "GET", "/payments/payment/3000000001/eet-receipts",
            None, None, None, None,
            id="get_eet_receipt_by_payment_id",
        ),
        pytest.param(
            lambda p: p.find_eet_receipts_by_filter(BODY),
            "POST", "/eet-receipts", ContentType.JSON, BODY, None, None,
            id="find_eet_receipts_by_filter",
        ),
    ],
)  # fmt: skip
def test_endpoint(
    payments: Payments,
    transport: FakeTransport,
    call: Callable[[Payments], Any],
    method: str,
    path: str,
    content_type: Optional[ContentType],
    json: Any,
    data: Any,
    params: Any,
):
    answer = make_response(200, {"id": 1})
    transport.queue(answer)

    response = call(payments)

    request = transport.last
    assert request.method.upper() == method
    assert request.url == GATEWAY_URL + path
    assert request.headers.get("Content-Type") == content_type
    assert request.json == json
    assert request.data == data
    assert request.params == params
    assert response.json == {"id": 1}


class TestCreatePayment:
    def test_defaults_target_and_lang(
        self, payments: Payments, transport: FakeTransport
    ):
        payments.create_payment({"amount": 100})

        request = transport.last
        assert request.method == "POST"
        assert request.url == GATEWAY_URL + "/payments/payment"
        assert request.headers["Content-Type"] == ContentType.JSON
        assert request.json == {
            "amount": 100,
            "target": {"type": "ACCOUNT", "goid": 8123456789},
            "lang": Language.CZECH,
        }

    def test_keeps_explicit_target_and_lang(
        self, payments: Payments, transport: FakeTransport
    ):
        target = {"type": "ACCOUNT", "goid": 8999999999}

        payments.create_payment(
            {"amount": 100, "target": target, "lang": Language.ENGLISH}
        )

        assert transport.last.json == {
            "amount": 100,
            "target": target,
            "lang": Language.ENGLISH,
        }
