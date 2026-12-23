from decimal import Decimal
import unittest

from app.models.business import Business
from app.services.invoice_service import money_text


class CurrencyFormattingTests(unittest.TestCase):

    def test_pkr(self):
        self.assertEqual(
            money_text(Decimal("25000.00"), "PKR"),
            "Rs. 25,000.00",
        )

    def test_usd_preserved(self):
        self.assertEqual(
            money_text("25000.00", "USD"),
            "USD 25,000.00",
        )

    def test_other_currency_preserved(self):
        self.assertEqual(
            money_text("100.50", "EUR"),
            "EUR 100.50",
        )

    def test_zero(self):
        self.assertEqual(money_text(0, "PKR"), "Rs. 0.00")

    def test_negative(self):
        self.assertEqual(
            money_text("-25000.50", "PKR"),
            "-Rs. 25,000.50",
        )

    def test_decimal_precision(self):
        self.assertEqual(
            money_text("99999999999999.99", "PKR"),
            "Rs. 99,999,999,999,999.99",
        )

    def test_invalid_amounts(self):
        for value in (None, "", "invalid", "NaN", "Infinity"):
            with self.subTest(value=value):
                self.assertEqual(money_text(value, "PKR"), "\u2014")

    def test_invalid_currency(self):
        for currency in (None, "", "pkr", "PK", "123"):
            with self.subTest(currency=currency):
                self.assertEqual(money_text(100, currency), "\u2014")

    def test_business_model_defaults(self):
        column = Business.__table__.c.currency
        self.assertEqual(column.default.arg, "PKR")
        self.assertEqual(column.server_default.arg, "PKR")


if __name__ == "__main__":
    unittest.main()
