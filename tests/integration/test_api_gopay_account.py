import csv
import logging
from datetime import date, timedelta

from gopay import Payments
from gopay.enums import Currency, PaymentInstrument, StatementGeneratingFormat
from tests.integration.assertions import assert_succeeded


class TestGopayAccount:
    def test_payment_instruments(self, payments: Payments, goid: str):
        response = payments.get_payment_instruments(goid, Currency.CZECH_CROWNS)
        logging.info(response.json)

        assert_succeeded(response)
        body = response.json
        assert body["groups"]
        instruments = {
            i["paymentInstrument"]: i for i in body["enabledPaymentInstruments"]
        }
        # Instruments the other tests pay with
        assert PaymentInstrument.PAYMENT_CARD in instruments
        assert PaymentInstrument.BANK_ACCOUNT in instruments
        for instrument in instruments.values():
            assert instrument["group"] in body["groups"]
        assert instruments[PaymentInstrument.BANK_ACCOUNT]["enabledSwifts"]

    def test_payment_instruments_all(self, payments: Payments, goid: str):
        response = payments.get_payment_instruments_all(goid)
        logging.info(response.json)

        assert_succeeded(response)
        body = response.json
        # Unlike the per-currency endpoint, instruments are keyed by their name
        instruments = body["enabledPaymentInstruments"]
        assert PaymentInstrument.PAYMENT_CARD in instruments
        assert PaymentInstrument.BANK_ACCOUNT in instruments
        for instrument in instruments.values():
            assert instrument["group"] in body["groups"]
            assert instrument["currencies"]
        assert instruments[PaymentInstrument.BANK_ACCOUNT]["enabledSwifts"]

        # Instruments enabled for CZK are listed with CZK among their currencies
        czk = payments.get_payment_instruments(goid, Currency.CZECH_CROWNS).json
        for instrument in czk["enabledPaymentInstruments"]:
            name = instrument["paymentInstrument"]
            assert Currency.CZECH_CROWNS in instruments[name]["currencies"]

    def test_statement_generating(self, payments: Payments, goid: str):
        date_to = date.today() - timedelta(days=1)
        date_from = date_to - timedelta(weeks=8)
        statement_request = {
            "date_from": date_from.isoformat(),
            "date_to": date_to.isoformat(),
            "goid": goid,
            "currency": Currency.CZECH_CROWNS,
            "format": StatementGeneratingFormat.CSV_A,
        }

        response = payments.get_account_statement(statement_request)
        logging.info(response)

        assert_succeeded(response)
        # CSV, not JSON
        assert response.json == {}
        header, *rows = csv.reader(
            response.raw_body.decode("utf-8").splitlines(), delimiter=";"
        )
        # Column names follow Accept-Language (cs-CZ for the default language)
        assert header == [
            "ID pohybu",
            "Datum",
            "Typ",
            "Protistrana",
            "ID objednávky/VS",
            "Částka",
            "Počáteční stav",
            "Koncový stav",
            "Měna",
            "ID Referenčního pohybu",
        ]
        for row in rows:
            assert len(row) == len(header)
            assert row[header.index("Měna")] == Currency.CZECH_CROWNS
