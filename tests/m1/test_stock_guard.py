"""Statement budget and tenant checks; locking itself requires the PostgreSQL gate."""
import unittest
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.models.inventory_movement import InventoryMovement
from app.models.product import Product
from app.services.stock_guard import lock_products, stock_after_lock


class StockGuardTests(unittest.TestCase):
    def test_basket_size_order_and_tenant_scope(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        for model in (Product, InventoryMovement):
            model.__table__.create(engine)
        tenant, other = uuid4(), uuid4()
        ids = sorted(uuid4() for _ in range(50))
        foreign = uuid4()
        with Session(engine) as db:
            for index, product_id in enumerate([*ids, foreign]):
                db.add(Product(id=product_id, business_id=other if product_id == foreign else tenant,
                               category_id=uuid4(), name="Synthetic", sku=str(index), barcode=str(index),
                               cost_price=Decimal("1.00"), selling_price=Decimal("2.00"), tax_rate=0))
            db.add(InventoryMovement(business_id=tenant, product_id=ids[0], movement_type="opening",
                                     quantity=Decimal("2.375"), created_by=uuid4()))
            db.commit()
        statements = []
        event.listen(engine, "before_cursor_execute", lambda *args: statements.append(args[2]))
        with Session(engine) as db:
            for size in (1, 50):
                statements.clear()
                products = lock_products(db, tenant, reversed(ids[:size]))
                balances = stock_after_lock(db, tenant, products)
                self.assertEqual(list(products), ids[:size])
                self.assertEqual(balances[ids[0]], Decimal("2.375"))
                self.assertEqual(sum(balances.values()), Decimal("2.375"))
                self.assertEqual(len(statements), 2)
            with self.assertRaises(HTTPException) as denied:
                lock_products(db, tenant, [ids[0], foreign])
            self.assertEqual(denied.exception.status_code, 404)


class PostingClaimBudgetTests(unittest.TestCase):
    def test_insert_returns_claim_and_replays_require_actor_match(self):
        from types import SimpleNamespace
        from app.models.posting import PostingRequest
        from app.services.posting import claim_operation

        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        PostingRequest.__table__.create(engine)
        statements = []
        event.listen(engine, "before_cursor_execute", lambda *args: statements.append(args[2]))
        actor = SimpleNamespace(id=uuid4(), business_id=uuid4())
        key = uuid4()
        with Session(engine) as db:
            claim, owned = claim_operation(db, actor, "checkout", key, "a" * 64)
            self.assertTrue(owned)
            self.assertEqual(claim.actor_id, actor.id)
            self.assertEqual(len(statements), 1)
            db.commit()
            statements.clear()
            replay, owned = claim_operation(db, actor, "checkout", key, "a" * 64)
            self.assertFalse(owned)
            self.assertEqual(replay.actor_id, actor.id)
            self.assertEqual(len(statements), 2)
            other = SimpleNamespace(id=uuid4(), business_id=actor.business_id)
            with self.assertRaises(HTTPException) as denied:
                claim_operation(db, other, "checkout", key, "a" * 64)
            self.assertEqual(denied.exception.status_code, 403)
