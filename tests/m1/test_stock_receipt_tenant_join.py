from tests.m1.sqlite_supplier_codes import install_supplier_codes
import unittest
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database.base import Base
from app.models.business import Business
from app.models.profile import Profile
from app.models.role import Role
from app.models.stock_receipt import StockReceipt
from app.models.supplier import Supplier
from app.services import stock_receipt_service


class StockReceiptJoinTests(unittest.TestCase):
    def test_cross_business_creator_cannot_be_returned(self):
        engine = create_engine("sqlite+pysqlite:///:memory:",
                               connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.addCleanup(install_supplier_codes(engine))
        Base.metadata.create_all(engine)
        a, b, role_a, role_b, profile_a, profile_b = [uuid4() for _ in range(6)]
        supplier_a, valid_receipt, malformed_receipt = uuid4(), uuid4(), uuid4()
        with Session(engine) as db:
            db.add_all([Business(id=a, name="A"), Business(id=b, name="B")])
            db.flush()
            db.add_all([Role(id=role_a, business_id=a, name="A role"),
                        Role(id=role_b, business_id=b, name="B role"),
                        Supplier(id=supplier_a, business_id=a, name="A supplier",
                                 contact_person="Synthetic", phone="0", email="a@example.invalid", address="Synthetic")])
            db.flush()
            db.add_all([Profile(id=profile_a, business_id=a, role_id=role_a, name="A employee"),
                        Profile(id=profile_b, business_id=b, role_id=role_b, name="B employee")])
            db.flush()
            db.add_all([
                StockReceipt(id=valid_receipt, business_id=a, supplier_id=supplier_a,
                             receipt_date=date.today(), total_cost=Decimal("1"), created_by=profile_a),
                StockReceipt(id=malformed_receipt, business_id=a, supplier_id=supplier_a,
                             receipt_date=date.today(), total_cost=Decimal("1"), created_by=profile_b),
            ])
            db.commit()
        actor = SimpleNamespace(business_id=a)
        try:
            with patch.object(stock_receipt_service, "tenant_session", lambda actor: Session(engine)):
                self.assertEqual(stock_receipt_service.get_stock_receipt(valid_receipt, actor)["created_by_name"],
                                 "A employee")
                with self.assertRaises(HTTPException) as denied:
                    stock_receipt_service.get_stock_receipt(malformed_receipt, actor)
                self.assertEqual(denied.exception.status_code, 404)
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
