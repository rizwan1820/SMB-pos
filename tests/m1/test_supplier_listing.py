from tests.m1.sqlite_supplier_codes import install_supplier_codes
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from app.models.supplier_category import SupplierCategory
from app.services import supplier_service


class SupplierListingTests(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        self.addCleanup(install_supplier_codes(self.engine))
        self.addCleanup(self.engine.dispose)

        for model in (SupplierCategory, Supplier):
            model.__table__.create(self.engine)

        self.db = Session(self.engine)
        self.addCleanup(self.db.close)

        self.actor = SimpleNamespace(
            id=uuid4(), business_id=uuid4()
        )

        self.category = SupplierCategory(
            business_id=self.actor.business_id,
            name="Hardware",
            status="active",
        )

        self.db.add(self.category)
        self.db.flush()

        self.db.add_all([
            Supplier(
                business_id=self.actor.business_id,
                name="Alpha Hardware",
                category_id=self.category.id,
                contact_person="Ahmed",
                phone="03001234567",
                alternative_phone="03101234567",
                email="alpha@example.com",
                city="Lahore",
                cnic="0012345678901",
                ntn="0012345",
                strn="123",
                status="active",
            ),
            Supplier(
                business_id=self.actor.business_id,
                name="Beta 100%",
                status="archived",
            ),
            Supplier(
                business_id=uuid4(),
                name="Foreign Supplier",
                city="Lahore",
                status="active",
            ),
        ])

        self.db.commit()

        self.authorization = self.enterContext(
            patch.object(
                supplier_service,
                "authorize_product_read",
            )
        )

    def listing(self, **kwargs):
        return supplier_service.get_suppliers_in_transaction(
            self.db, self.actor, **kwargs
        )

    def test_legacy_response_and_tenant_isolation(self):
        rows = self.listing()
        self.assertIsInstance(rows, list)
        self.assertEqual(len(rows), 2)
        self.assertEqual(
            {row["business_id"] for row in rows},
            {self.actor.business_id},
        )

    def test_expanded_search(self):
        for term in (
            "alpha", "Ahmed", "0300123",
            "0310123", "example.com", "Lahore",
        ):
            with self.subTest(term=term):
                page = self.listing(
                    search=term, include_total=True
                )
                self.assertEqual(page["total"], 1)
                self.assertEqual(
                    page["items"][0]["name"],
                    "Alpha Hardware",
                )

    def test_literal_wildcard_search(self):
        rows = self.listing(search="%")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Beta 100%")

    def test_category_filter(self):
        rows = self.listing(category_id=self.category.id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            rows[0]["category_id"], self.category.id
        )
        self.assertEqual(
            self.listing(category_id=uuid4()), []
        )

    def test_historical_inactive_supplier_filtering(self):
        self.db.add(Supplier(
            business_id=self.actor.business_id,
            name="Historical inactive supplier",
            status="inactive",
        ))
        self.db.add(Supplier(
            business_id=uuid4(),
            name="Foreign inactive supplier",
            status="inactive",
        ))
        self.db.commit()

        rows = self.listing(status="inactive")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "inactive")
        self.assertEqual(rows[0]["name"], "Historical inactive supplier")
        self.assertEqual(len(self.listing()), 3)
        self.assertEqual(len(self.listing(active_only=True)), 1)

        with self.assertRaises(HTTPException) as error:
            self.listing(active_only=True, status="inactive")

        self.assertEqual(error.exception.status_code, 422)

    def test_status_filter(self):
        self.assertEqual(
            len(self.listing(status="active")), 1
        )
        self.assertEqual(
            len(self.listing(active_only=True)), 1
        )
        self.assertEqual(
            self.listing(status="archived")[0]["name"],
            "Beta 100%",
        )

    def test_combined_filters(self):
        page = self.listing(
            category_id=self.category.id,
            status="active",
            search="Lahore",
            include_total=True,
        )
        self.assertEqual(page["total"], 1)

    def test_conflicting_status_filters(self):
        with self.assertRaises(HTTPException) as error:
            self.listing(active_only=True, status="archived")
        self.assertEqual(error.exception.status_code, 422)

    def test_masked_identifiers(self):
        row = self.listing(search="Alpha")[0]

        for field in ("cnic", "ntn", "strn"):
            self.assertNotIn(field, row)

        self.assertEqual(
            row["cnic_masked"], "*********8901"
        )
        self.assertEqual(row["ntn_masked"], "***2345")
        self.assertEqual(row["strn_masked"], "***")

    def test_tax_identifiers_not_searchable(self):
        self.assertEqual(
            self.listing(search="0012345678901"), []
        )

    def test_pagination_and_sorting(self):
        first = self.listing(
            limit=1, offset=0, include_total=True,
            sort_order="desc",
        )
        second = self.listing(
            limit=1, offset=1, include_total=True,
            sort_order="desc",
        )

        self.assertEqual(first["total"], 2)
        self.assertEqual(second["total"], 2)
        self.assertEqual(
            first["items"][0]["name"], "Beta 100%"
        )
        self.assertNotEqual(
            first["items"][0]["id"],
            second["items"][0]["id"],
        )

    def test_permission_denial(self):
        self.authorization.side_effect = HTTPException(
            403, "Permission denied"
        )

        with self.assertRaises(HTTPException) as error:
            self.listing()

        self.assertEqual(error.exception.status_code, 403)

        self.authorization.assert_called_once_with(
            self.db, self.actor, "suppliers.read"
        )


if __name__ == "__main__":
    unittest.main()
