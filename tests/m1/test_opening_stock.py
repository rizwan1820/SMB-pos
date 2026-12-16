from datetime import date
from decimal import Decimal
from unittest import TestCase
from pydantic import ValidationError
from app.schemas.product import ProductCreate
from app.schemas.inventory import OpeningStockCreate
from uuid import uuid4

class OpeningSchemaTests(TestCase):
    def test_name_only(self):
        self.assertIsNone(ProductCreate(name="Synthetic").opening_stock)

    def test_required_snapshots(self):
        for fields in ({}, {"opening_unit_cost": "0"}, {"effective_date": "2026-12-16"}):
            with self.assertRaises(ValidationError):
                OpeningStockCreate(product_id=uuid4(), quantity="1", **fields)

    def test_nested_exact_and_zero(self):
        for cost in ("0", "1234567890.12"):
            row = ProductCreate(name="Synthetic", opening_stock=dict(quantity="0.125", opening_unit_cost=cost, effective_date="2026-12-16"))
            self.assertEqual(row.opening_stock.quantity, Decimal("0.125"))
            self.assertEqual(row.opening_stock.opening_unit_cost, Decimal(cost))
            self.assertEqual(row.opening_stock.effective_date, date(2026,12,16))

    def test_invalid_fields(self):
        for field, value in (("quantity","0"),("quantity","1.0001"),("opening_unit_cost","-1"),("opening_unit_cost","1.001"),("effective_date","invalid")):
            fields=dict(quantity="1", opening_unit_cost="0", effective_date="2026-12-16")
            fields[field]=value
            with self.assertRaises(ValidationError):
                ProductCreate(name="Synthetic", opening_stock=fields)


from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from fastapi import HTTPException, FastAPI
from fastapi.testclient import TestClient
from app.services import inventory_service as service
from app.schemas.stock_quantity import StockRoute


class OpeningPostingTests(TestCase):
    def setUp(self):
        self.actor = SimpleNamespace(id=uuid4(), business_id=uuid4())
        self.stock = OpeningStockCreate(product_id=uuid4(), quantity="0.125", opening_unit_cost="0", effective_date="2026-12-16")
        self.db = MagicMock()
        self.key = uuid4()

    def test_key_required(self):
        with self.assertRaises(HTTPException) as error:
            service.create_opening_stock(self.stock, self.actor)
        self.assertEqual(error.exception.status_code, 422)

    def test_replay_skips_date_movement_and_allocation(self):
        from app.services.posting import opening_fingerprint
        result = {"id": str(uuid4())}
        claim = SimpleNamespace(fingerprint=opening_fingerprint(self.stock), result=result)
        with patch.object(service, "tenant_session", return_value=self.db), patch("app.services.product_service.authorize_product_mutation") as auth, patch("app.services.posting.claim_operation", return_value=(claim,False)), patch.object(service,"opening_in_transaction") as movement:
            self.assertEqual(service.create_opening_stock(self.stock,self.actor,self.key),result)
            auth.assert_called_once_with(self.db,self.actor,"inventory.opening.post")
            movement.assert_not_called()
            self.db.commit.assert_not_called()

    def test_changed_payload_conflicts(self):
        claim=SimpleNamespace(fingerprint="different",result={"id":"old"})
        with patch.object(service,"tenant_session",return_value=self.db), patch("app.services.product_service.authorize_product_mutation"), patch("app.services.posting.claim_operation",return_value=(claim,False)):
            with self.assertRaises(HTTPException) as error:
                service.create_opening_stock(self.stock,self.actor,self.key)
            self.assertEqual(error.exception.status_code,409)
            self.db.rollback.assert_called_once()

    def test_permission_failure_precedes_claim(self):
        with patch.object(service,"tenant_session",return_value=self.db), patch("app.services.product_service.authorize_product_mutation",side_effect=HTTPException(403,"denied")), patch("app.services.posting.claim_operation") as claim:
            with self.assertRaises(HTTPException):
                service.create_opening_stock(self.stock,self.actor,self.key)
            claim.assert_not_called()
            self.db.commit.assert_not_called()

    def test_combined_failure_rolls_back_without_commit(self):
        product=ProductCreate(name="Synthetic", opening_stock=self.stock.model_dump(exclude={"product_id"}))
        claim=SimpleNamespace(result=None)
        with patch.object(service,"tenant_session",return_value=self.db), patch("app.services.product_service.authorize_product_mutation"), patch("app.services.posting.claim_operation",return_value=(claim,True)), patch("app.services.product_service.create_product_in_transaction",return_value=SimpleNamespace(id=uuid4())) as create, patch.object(service,"opening_in_transaction",side_effect=RuntimeError("failure")):
            with self.assertRaises(RuntimeError):
                service.post_opening(product.opening_stock,self.actor,self.key,product=product)
            create.assert_called_once()
            self.db.rollback.assert_called_once()
            self.db.commit.assert_not_called()
            self.assertIsNone(claim.result)

    def test_lock_before_history_and_reject_archived(self):
        with patch.object(service,"lock_products",return_value={self.stock.product_id:SimpleNamespace(status="archived")}) as lock:
            with self.assertRaises(HTTPException):
                service.opening_in_transaction(self.db,self.stock,self.actor,self.stock.product_id)
            lock.assert_called_once()
            self.db.execute.assert_not_called()

    def test_existing_movement_denied(self):
        self.db.execute.return_value.first.return_value=(uuid4(),)
        with patch.object(service,"lock_products",return_value={self.stock.product_id:SimpleNamespace(status="active")}):
            with self.assertRaises(HTTPException) as error:
                service.opening_in_transaction(self.db,self.stock,self.actor,self.stock.product_id)
            self.assertEqual(error.exception.status_code,409)
            self.db.add.assert_not_called()

    def test_business_midnight_and_wrong_dates(self):
        from datetime import datetime, timezone
        from app.services.business_time import business_date
        self.db.execute.return_value.first.return_value=None
        self.db.execute.return_value.scalar_one.return_value="Asia/Karachi"
        for instant, accepted in ((datetime(2026,12,15,18,59,tzinfo=timezone.utc),False),(datetime(2026,12,15,19,0,tzinfo=timezone.utc),True),(datetime(2026,12,16,19,0,tzinfo=timezone.utc),False)):
            with patch.object(service,"lock_products",return_value={self.stock.product_id:SimpleNamespace(status="active")}), patch("app.services.business_time.business_date",side_effect=lambda zone: business_date(zone,instant)):
                if accepted:
                    movement=service.opening_in_transaction(self.db,self.stock,self.actor,self.stock.product_id)
                    self.assertEqual(movement.opening_unit_cost,Decimal("0"))
                else:
                    with self.assertRaises(HTTPException) as error:
                        service.opening_in_transaction(self.db,self.stock,self.actor,self.stock.product_id)
                    self.assertEqual(error.exception.status_code,422)

    def test_nested_http_decimal_precision(self):
        app=FastAPI()
        app.router.route_class=StockRoute
        @app.post("/product")
        def create(body:ProductCreate):
            return str(body.opening_stock.quantity)
        with TestClient(app) as client:
            for cost,status in (("1.23000000000000000001",422),("0",200)):
                raw='{"name":"Synthetic","opening_stock":{"quantity":0.125,"opening_unit_cost":'+cost+',"effective_date":"2026-12-16"}}'
                self.assertEqual(client.post("/product",content=raw,headers={"Content-Type":"application/json"}).status_code,status)


class OpeningTransactionTests(TestCase):
    """Real offline SQL transactions; PostgreSQL RLS/locks remain a separate gate."""
    def setUp(self):
        from sqlalchemy import create_engine, event
        from sqlalchemy.orm import Session
        from app.models.business import Business
        from app.models.profile import Profile
        from app.models.role import Role
        from app.models.permission import Permission
        from app.models.role_permission import RolePermission
        from app.models.product import Product
        from app.models.product_sku_counter import ProductSkuCounter
        from app.models.inventory_movement import InventoryMovement
        from app.models.posting import PostingRequest
        self.engine=create_engine("sqlite://")
        self.addCleanup(self.engine.dispose)
        @event.listens_for(self.engine,"connect")
        def functions(conn,_):
            conn.create_function("now",0,lambda: "2026-12-16 00:00:00")
        self.models=(Business,Profile,Role,Permission,RolePermission,Product,ProductSkuCounter,InventoryMovement,PostingRequest)
        for model in self.models:
            model.__table__.create(self.engine)
        self.actor=SimpleNamespace(id=uuid4(),business_id=uuid4(),role_id=uuid4(),session_epoch=0,is_platform_admin=False)
        self.factory=lambda: Session(self.engine)
        with self.factory() as db:
            db.add(Business(id=self.actor.business_id,name="Synthetic",timezone="Asia/Karachi"))
            db.add(Role(id=self.actor.role_id,business_id=self.actor.business_id,name="Synthetic"))
            db.add(Profile(id=self.actor.id,business_id=self.actor.business_id,role_id=self.actor.role_id,name="Synthetic",session_epoch=0))
            for name in ("products.create","inventory.opening.post"):
                permission=Permission(id=uuid4(),name=name)
                db.add(permission)
                db.add(RolePermission(role_id=self.actor.role_id,permission_id=permission.id,business_id=self.actor.business_id))
            db.commit()
        self.enterContext(patch.object(service,"tenant_session",side_effect=lambda _:self.factory()))
        self.enterContext(patch("app.services.business_time.business_date",return_value=date(2026,12,16)))
        self.product=ProductCreate(name="Synthetic",opening_stock=dict(quantity="0.125",opening_unit_cost="12.34",effective_date="2026-12-16"))

    def post(self,key=None):
        return service.post_opening(self.product.opening_stock,self.actor,key or uuid4(),product=self.product)

    def test_commit_replay_original_snapshot_and_duplicate(self):
        from app.models.product import Product
        from app.models.product_sku_counter import ProductSkuCounter
        from app.models.inventory_movement import InventoryMovement
        from uuid import UUID
        key=uuid4()
        result=self.post(key)
        self.assertEqual(result["product"]["sku"],"SKU-000001")
        with self.factory() as db:
            row=db.get(Product,UUID(result["product"]["id"]))
            row.name="Changed later"
            db.commit()
        with patch("app.services.business_time.business_date",return_value=date(2026,12,17)):
            self.assertEqual(self.post(key),result)
        with self.factory() as db:
            self.assertEqual(db.query(Product).count(),1)
            self.assertEqual(db.query(InventoryMovement).count(),1)
            self.assertEqual(db.query(ProductSkuCounter).one().last_value,1)
            movement=db.query(InventoryMovement).one()
            self.assertEqual(movement.quantity,Decimal("0.125"))
            self.assertEqual(movement.opening_unit_cost,Decimal("12.34"))
        stock=OpeningStockCreate(product_id=UUID(result["product"]["id"]),**self.product.opening_stock.model_dump())
        with self.assertRaises(HTTPException) as error:
            service.create_opening_stock(stock,self.actor,uuid4())
        self.assertEqual(error.exception.status_code,409)

    def test_failure_rolls_back_all_four_records(self):
        from app.models.product import Product
        from app.models.product_sku_counter import ProductSkuCounter
        from app.models.inventory_movement import InventoryMovement
        from app.models.posting import PostingRequest
        original=service.opening_in_transaction
        def fail(*args):
            original(*args)
            raise RuntimeError("Synthetic failure after movement flush")
        with patch.object(service,"opening_in_transaction",side_effect=fail):
            with self.assertRaises(RuntimeError):
                self.post()
        with self.factory() as db:
            for model in (Product,ProductSkuCounter,InventoryMovement,PostingRequest):
                self.assertEqual(db.query(model).count(),0,model.__name__)

    def test_stale_session_and_foreign_business_denied(self):
        for field,value in (("session_epoch",1),("business_id",uuid4()),("role_id",uuid4())):
            original=getattr(self.actor,field)
            setattr(self.actor,field,value)
            try:
                with self.assertRaises(HTTPException) as error:
                    self.post()
                self.assertEqual(error.exception.status_code,403)
            finally:
                setattr(self.actor,field,original)

    def test_other_actor_cannot_replay(self):
        from app.models.profile import Profile
        key=uuid4()
        self.post(key)
        self.actor.id=uuid4()
        with self.factory() as db:
            db.add(Profile(id=self.actor.id,business_id=self.actor.business_id,role_id=self.actor.role_id,name="Other",session_epoch=0))
            db.commit()
        with self.assertRaises(HTTPException) as error:
            self.post(key)
        self.assertEqual(error.exception.status_code,403)


    def test_missing_opening_permission_and_foreign_product(self):
        from app.models.permission import Permission
        from app.models.role_permission import RolePermission
        stock=OpeningStockCreate(product_id=uuid4(),**self.product.opening_stock.model_dump())
        with self.assertRaises(HTTPException) as error:
            service.create_opening_stock(stock,self.actor,uuid4())
        self.assertEqual(error.exception.status_code,404)
        with self.factory() as db:
            permission=db.query(Permission).filter_by(name="inventory.opening.post").one()
            db.query(RolePermission).filter_by(permission_id=permission.id).delete()
            db.commit()
        with self.assertRaises(HTTPException) as error:
            self.post()
        self.assertEqual(error.exception.status_code,403)

    def test_real_changed_payload_conflict(self):
        key=uuid4()
        self.post(key)
        self.product.name="Different"
        with self.assertRaises(HTTPException) as error:
            self.post(key)
        self.assertEqual(error.exception.status_code,409)

    def test_ordinary_name_only_response_preserved(self):
        from app.services import product_service
        from app.models.product import Product
        with patch.object(product_service,"tenant_session",side_effect=lambda _:self.factory()):
            result=product_service.create_product(ProductCreate(name="Name only"),self.actor)
        self.assertIsInstance(result,Product)
        self.assertEqual(result.name,"Name only")
        self.assertEqual(result.sku,"SKU-000001")

    def test_combined_opening_requires_both_permissions(self):
        from app.models.permission import Permission
        from app.models.role_permission import RolePermission
        with self.factory() as db:
            permission = db.query(Permission).filter_by(name="products.create").one()
            db.query(RolePermission).filter_by(permission_id=permission.id).delete()
            db.commit()
        with self.assertRaises(HTTPException) as error:
            self.post()
        self.assertEqual(error.exception.status_code, 403)
