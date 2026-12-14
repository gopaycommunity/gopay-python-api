"""
Request payloads shared by the integration tests.
"""

from gopay.enums import BankSwiftCode, Currency, Language, PaymentInstrument


def new_base_payment() -> dict:
    """A fresh payment payload (tests modify it, so every call builds a new one)."""
    return {
        "payer": {
            "allowed_payment_instruments": [
                PaymentInstrument.BANK_ACCOUNT,
                PaymentInstrument.PAYMENT_CARD,
            ],
            "allowed_swifts": [
                BankSwiftCode.CESKA_SPORITELNA,
                BankSwiftCode.RAIFFEISENBANK,
            ],
            "default_swift": BankSwiftCode.CESKA_SPORITELNA,
            "default_payment_instrument": PaymentInstrument.BANK_ACCOUNT,
            "contact": {
                "email": "test.test@gopay.cz",
            },
        },
        "order_number": "6789",
        "amount": "1900",
        "currency": Currency.CZECH_CROWNS,
        "order_description": "6789Description",
        "lang": Language.CZECH,  # if lang is not specified, then default lang is used
        "additional_params": [{"name": "AdditionalKey", "value": "AdditionalValue"}],
        "items": [
            {"name": "Item01", "amount": "1900", "count": "1"},
        ],
        "callback": {
            "return_url": "https://eshop123.cz/return",
            "notification_url": "https://eshop123.cz/notify",
        },
    }
