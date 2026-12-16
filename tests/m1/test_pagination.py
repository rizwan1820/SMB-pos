from unittest import TestCase
from unittest.mock import MagicMock

from app.services.pagination import paginate_query


class PaginationTests(TestCase):
    def setUp(self):
        self.query = MagicMock()
        self.query.order_by.return_value.count.return_value = 51
        self.query.limit.return_value.offset.return_value.all.return_value = ["item"]

    def test_legacy_response_without_count(self):
        result = paginate_query(self.query, limit=25, offset=50)

        self.assertEqual(result, ["item"])
        self.query.order_by.assert_not_called()
        self.query.limit.assert_called_once_with(25)
        self.query.limit.return_value.offset.assert_called_once_with(50)

    def test_count_enabled_response(self):
        result = paginate_query(
            self.query, limit=25, offset=50, include_total=True
        )

        self.assertEqual(result, {
            "items": ["item"],
            "total": 51,
            "limit": 25,
            "offset": 50,
        })

        self.query.order_by.assert_called_once_with(None)
        self.query.order_by.return_value.count.assert_called_once_with()

    def test_empty_page_preserves_total(self):
        self.query.limit.return_value.offset.return_value.all.return_value = []

        result = paginate_query(
            self.query, limit=25, offset=75, include_total=True
        )

        self.assertEqual(result["items"], [])
        self.assertEqual(result["total"], 51)

    def test_invalid_bounds(self):
        for limit, offset in ((0, 0), (101, 0), (25, -1)):
            with self.subTest(limit=limit, offset=offset):
                with self.assertRaises(ValueError):
                    paginate_query(
                        self.query, limit=limit, offset=offset
                    )

        self.query.limit.assert_not_called()
        self.query.order_by.assert_not_called()
