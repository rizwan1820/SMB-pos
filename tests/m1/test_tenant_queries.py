from tests.m1.sqlite_supplier_codes import install_supplier_codes
import unittest
from types import SimpleNamespace
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models.business import Business
from app.models.category import Category
from app.models.product import Product
from app.models.supplier import Supplier
from app.models.supplier_category import SupplierCategory
from app.models.product_supplier import ProductSupplier
from app.models.profile import Profile
from app.models.role import Role
from app.models.permission import Permission
from app.models.role_permission import RolePermission
from app.services import category_service, product_service


class TenantQueryTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        self.addCleanup(install_supplier_codes(self.engine))
        for model in (
            Business, Category, Product, Role, Profile,
            Permission, RolePermission, SupplierCategory,
            Supplier, ProductSupplier,
        ):
            model.__table__.create(self.engine)
        self.a, self.b = uuid4(), uuid4()
        self.category_a, self.category_b = uuid4(), uuid4()
        self.product_b = uuid4()
        self.actor = SimpleNamespace(
            id=uuid4(),
            business_id=self.a,
            role_id=uuid4(),
            is_platform_admin=False,
            session_epoch=1,
        )
        with Session(self.engine) as db:
            db.add_all([
                Business(id=self.a, name="Tenant A"),
                Business(id=self.b, name="Tenant B"),
                Category(id=self.category_a, business_id=self.a, name="A category"),
                Category(id=self.category_b, business_id=self.b, name="B category"),
            ])
            db.flush()
            db.add(Role(
                id=self.actor.role_id,
                business_id=self.a,
                name="Synthetic owner",
                is_owner=True,
            ))
            db.add(Profile(
                id=self.actor.id,
                business_id=self.a,
                role_id=self.actor.role_id,
                name="Synthetic actor",
                status="active",
            ))

            for name in ("products.create", "products.update", "suppliers.read"):
                permission = Permission(id=uuid4(), name=name)
                db.add(permission)
                db.add(RolePermission(
                    business_id=self.a,
                    role_id=self.actor.role_id,
                    permission_id=permission.id,
                ))

            db.add(Product(
                id=self.product_b, business_id=self.b, category_id=self.category_b,
                name="B-only product", sku="B-1", barcode="B-1",
                cost_price=Decimal("1.00"), selling_price=Decimal("2.00"),
                tax_rate=Decimal("0"),
            ))
            db.commit()

    def test_created_product_is_complete_without_post_commit_checkout(self):
        from sqlalchemy import event
        from app.schemas.product import ProductCreate
        checkouts = []
        statements = []
        event.listen(self.engine, "checkout", lambda *_: checkouts.append(1))
        event.listen(self.engine, "before_cursor_execute", lambda *args: statements.append(args[2]))
        with patch.object(product_service, "tenant_session", lambda _: Session(self.engine)):
            created = product_service.create_product(ProductCreate(
                category_id=self.category_a, name="Synthetic created", sku="manual-unique",
                barcode="synthetic", cost_price="1.00", selling_price="2.00", tax_rate="0", low_stock_threshold=0,
            ), self.actor)
        self.assertEqual(created.sku, "manual-unique")
        self.assertEqual(created.status, "active")
        self.assertIsNotNone(created.id)
        self.assertIsNotNone(created.created_at)
        self.assertIsNotNone(created.updated_at)
        self.assertEqual(len(checkouts), 1)
        self.assertEqual(len(statements), 6)  # authorization x2, category, savepoint, INSERT, release

    def test_archive_and_supplier_assignment_require_current_update_grant(self):
        from app.schemas.product import ProductCreate
        with patch.object(product_service, "tenant_session", lambda _: Session(self.engine)):
            created = product_service.create_product(ProductCreate(
                category_id=self.category_a, name="Synthetic", sku="archive-auth", barcode="synthetic",
                cost_price="1", selling_price="2", tax_rate="0", low_stock_threshold=0,
            ), self.actor)
            # An authorized request reaches tenant ownership validation.
            with self.assertRaises(HTTPException) as foreign:
                product_service.assign_supplier_to_product(self.product_b, uuid4(), self.actor)
            self.assertEqual(foreign.exception.status_code, 404)
            with Session(self.engine) as db:
                permission = db.query(Permission).filter_by(name="products.update").one()
                db.query(RolePermission).filter_by(role_id=self.actor.role_id, permission_id=permission.id).delete()
                db.commit()
            for action in (
                lambda: product_service.archive_product(created.id, self.actor),
                lambda: product_service.assign_supplier_to_product(created.id, uuid4(), self.actor),
            ):
                with self.assertRaises(HTTPException) as denied:
                    action()
                self.assertEqual(denied.exception.status_code, 403)
            with Session(self.engine) as db:
                self.assertEqual(db.get(Product, created.id).status, "active")

    def test_archive_and_supplier_assignment_reject_stale_session(self):
        actor = SimpleNamespace(**{**vars(self.actor), "session_epoch": 0})
        with patch.object(product_service, "tenant_session", lambda _: Session(self.engine)):
            for action in (
                lambda: product_service.archive_product(self.product_b, actor),
                lambda: product_service.assign_supplier_to_product(self.product_b, uuid4(), actor),
            ):
                with self.assertRaises(HTTPException) as denied:
                    action()
                self.assertEqual(denied.exception.status_code, 403)

    def seed_product_supplier_security(self):
        product_id = uuid4()
        active_id = uuid4()
        archived_id = uuid4()
        foreign_id = uuid4()

        with Session(self.engine) as db:
            db.add(Product(
                id=product_id,
                business_id=self.a,
                category_id=self.category_a,
                name="Synthetic product",
                sku="SECURITY-TEST",
                barcode="SECURITY-TEST",
                cost_price=Decimal("1"),
                selling_price=Decimal("2"),
                tax_rate=Decimal("0"),
                status="active",
            ))

            db.add_all([
                Supplier(
                    id=active_id,
                    business_id=self.a,
                    name="Synthetic active supplier",
                    status="active",
                    version=1,
                    cnic="0012345678901",
                    ntn="001234567",
                    strn="0012345678901",
                ),
                Supplier(
                    id=archived_id,
                    business_id=self.a,
                    name="Synthetic archived supplier",
                    status="archived",
                    version=1,
                ),
                Supplier(
                    id=foreign_id,
                    business_id=self.b,
                    name="Foreign supplier",
                    status="active",
                    version=1,
                ),
            ])

            db.commit()

        return product_id, active_id, archived_id, foreign_id

    def revoke_supplier_read(self):
        with Session(self.engine) as db:
            permission = db.query(Permission).filter_by(
                name="suppliers.read"
            ).one()

            db.query(RolePermission).filter_by(
                role_id=self.actor.role_id,
                permission_id=permission.id,
            ).delete()

            db.commit()

    def test_supplier_assignment_requires_supplier_read(self):
        product_id, active_id, _, _ = (
            self.seed_product_supplier_security()
        )

        self.revoke_supplier_read()

        with patch.object(
            product_service, "tenant_session",
            lambda _: Session(self.engine),
        ):
            with self.assertRaises(HTTPException) as denied:
                product_service.assign_supplier_to_product(
                    product_id, active_id, self.actor
                )

            self.assertEqual(denied.exception.status_code, 403)

        with Session(self.engine) as db:
            self.assertEqual(db.query(ProductSupplier).count(), 0)

    def test_product_supplier_listing_requires_supplier_read(self):
        product_id, _, _, _ = (
            self.seed_product_supplier_security()
        )

        self.revoke_supplier_read()

        with patch.object(
            product_service, "tenant_session",
            lambda _: Session(self.engine),
        ):
            with self.assertRaises(HTTPException) as denied:
                product_service.get_suppliers_for_product(
                    product_id, self.actor
                )

            self.assertEqual(denied.exception.status_code, 403)

    def test_foreign_supplier_assignment_denied(self):
        product_id, _, _, foreign_id = (
            self.seed_product_supplier_security()
        )

        with patch.object(
            product_service, "tenant_session",
            lambda _: Session(self.engine),
        ):
            with self.assertRaises(HTTPException) as denied:
                product_service.assign_supplier_to_product(
                    product_id, foreign_id, self.actor
                )

            self.assertEqual(denied.exception.status_code, 404)

    def test_archived_supplier_assignment_denied(self):
        product_id, _, archived_id, _ = (
            self.seed_product_supplier_security()
        )

        with patch.object(
            product_service, "tenant_session",
            lambda _: Session(self.engine),
        ):
            with self.assertRaises(HTTPException) as denied:
                product_service.assign_supplier_to_product(
                    product_id, archived_id, self.actor
                )

            self.assertEqual(denied.exception.status_code, 409)

        with Session(self.engine) as db:
            self.assertEqual(db.query(ProductSupplier).count(), 0)

    def test_active_supplier_assignment_and_masked_listing(self):
        product_id, active_id, _, _ = (
            self.seed_product_supplier_security()
        )

        with patch.object(
            product_service, "tenant_session",
            lambda _: Session(self.engine),
        ):
            link = product_service.assign_supplier_to_product(
                product_id, active_id, self.actor
            )

            self.assertEqual(link.supplier_id, active_id)
            self.assertEqual(link.business_id, self.a)

            rows = product_service.get_suppliers_for_product(
                product_id, self.actor
            )

        self.assertEqual(len(rows), 1)

        row = rows[0]

        self.assertEqual(row["id"], active_id)

        for field, original in (
            ("cnic", "0012345678901"),
            ("ntn", "001234567"),
            ("strn", "0012345678901"),
        ):
            self.assertNotIn(field, row)

            masked = row[field + "_masked"]

            self.assertNotEqual(masked, original)
            self.assertEqual(masked[-4:], original[-4:])
            self.assertTrue(
                all(char == "*" for char in masked[:-4])
            )

    def test_existing_archived_supplier_relationship_preserved(self):
        product_id, _, archived_id, _ = (
            self.seed_product_supplier_security()
        )

        with Session(self.engine) as db:
            db.add(ProductSupplier(
                business_id=self.a,
                product_id=product_id,
                supplier_id=archived_id,
            ))

            db.commit()

        with patch.object(
            product_service, "tenant_session",
            lambda _: Session(self.engine),
        ):
            rows = product_service.get_suppliers_for_product(
                product_id, self.actor
            )

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], archived_id)
        self.assertEqual(rows[0]["status"], "archived")

    def test_foreign_product_supplier_listing_denied(self):
        with patch.object(
            product_service, "tenant_session",
            lambda _: Session(self.engine),
        ):
            with self.assertRaises(HTTPException) as denied:
                product_service.get_suppliers_for_product(
                    self.product_b, self.actor
                )

            self.assertEqual(denied.exception.status_code, 404)

    def test_product_supplier_listing_filters_relationship_tenant(self):
        product_id, active_id, _, _ = (
            self.seed_product_supplier_security()
        )

        # Deliberately inconsistent relationship in SQLite.
        # Production tenant constraints should prevent this.
        with Session(self.engine) as db:
            db.add(ProductSupplier(
                business_id=self.b,
                product_id=product_id,
                supplier_id=active_id,
            ))

            db.commit()

        with patch.object(
            product_service, "tenant_session",
            lambda _: Session(self.engine),
        ):
            rows = product_service.get_suppliers_for_product(
                product_id, self.actor
            )

        self.assertEqual(rows, [])

    def tearDown(self):
        self.engine.dispose()

    def test_list_and_search_do_not_return_other_business(self):
        with patch.object(product_service, "tenant_session", lambda actor: Session(self.engine)):
            self.assertEqual(product_service.get_products_for_business(SimpleNamespace(business_id=self.a)), [])
            self.assertEqual(product_service.get_products_for_business(SimpleNamespace(business_id=self.a), search="B-only"), [])
            self.assertEqual(len(product_service.get_products_for_business(SimpleNamespace(business_id=self.b))), 1)

    def test_direct_id_and_related_category_are_denied(self):
        from app.schemas.product import ProductCreate
        with patch.object(product_service, "tenant_session", lambda actor: Session(self.engine)):
            with self.assertRaises(HTTPException) as denied:
                product_service.archive_product(self.product_b, self.actor)
            self.assertEqual(denied.exception.status_code, 404)
            with self.assertRaises(HTTPException) as denied:
                product_service.create_product(
                    ProductCreate(**{
                        "category_id": self.category_b, "name": "X", "sku": "X",
                        "barcode": "X", "cost_price": Decimal("1"),
                        "selling_price": Decimal("2"), "tax_rate": Decimal("0"),
                        "low_stock_threshold": 0,
                    }), self.actor,
                )
            self.assertEqual(denied.exception.status_code, 404)
        with patch.object(category_service, "tenant_session", lambda actor: Session(self.engine)):
            self.assertEqual([row.id for row in category_service.get_categories_for_business(SimpleNamespace(business_id=self.a))], [self.category_a])



    def test_product_mutation_permissions(self):
        with Session(self.engine) as db:
            for permission in ("products.create", "products.update"):
                product_service.authorize_product_mutation(
                    db, self.actor, permission
                )

            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_mutation(
                    db, self.actor, "ungranted.permission"
                )
            self.assertEqual(denied.exception.status_code, 403)

    def test_product_mutation_rejects_revoked_permission(self):
        with Session(self.engine) as db:
            permission = db.query(Permission).filter_by(
                name="products.create"
            ).one()

            db.query(RolePermission).filter_by(
                role_id=self.actor.role_id,
                permission_id=permission.id,
            ).delete()
            db.commit()

            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_mutation(
                    db, self.actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 403)

            product_service.authorize_product_mutation(
                db, self.actor, "products.update"
            )

    def test_product_mutation_rejects_inactive_employee(self):
        with Session(self.engine) as db:
            profile = db.get(Profile, self.actor.id)
            profile.status = "inactive"
            db.commit()

            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_mutation(
                    db, self.actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 403)

    def test_product_mutation_rejects_foreign_tenant(self):
        actor = SimpleNamespace(
            id=self.actor.id,
            business_id=self.b,
            role_id=self.actor.role_id,
            is_platform_admin=False,
            session_epoch=1,
        )

        with Session(self.engine) as db:
            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_mutation(
                    db, actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 403)

    def test_product_mutation_rejects_platform_admin(self):
        actor = SimpleNamespace(
            id=self.actor.id,
            business_id=self.a,
            role_id=self.actor.role_id,
            is_platform_admin=True,
        )

        with Session(self.engine) as db:
            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_mutation(
                    db, actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 403)


    def test_product_mutation_rejects_stale_session_epoch(self):
        with Session(self.engine) as db:
            profile = db.get(Profile, self.actor.id)
            profile.session_epoch += 1
            db.commit()

            for permission in ("products.create", "products.update"):
                with self.assertRaises(HTTPException) as denied:
                    product_service.authorize_product_mutation(
                        db, self.actor, permission
                    )
                self.assertEqual(denied.exception.status_code, 403)

    def test_product_mutation_rejects_missing_session_epoch(self):
        self.actor.session_epoch = None

        with Session(self.engine) as db:
            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_mutation(
                    db, self.actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 401)


    def test_product_read_permissions(self):
        with Session(self.engine) as db:
            for permission in ("products.create", "products.update"):
                product_service.authorize_product_read(
                    db, self.actor, permission
                )

            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_read(
                    db, self.actor, "ungranted.permission"
                )
            self.assertEqual(denied.exception.status_code, 403)


    def test_product_read_rejects_revoked_permission(self):
        with Session(self.engine) as db:
            permission = db.query(Permission).filter_by(
                name="products.create"
            ).one()

            db.query(RolePermission).filter_by(
                role_id=self.actor.role_id,
                permission_id=permission.id,
            ).delete()
            db.commit()

            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_read(
                    db, self.actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 403)

            product_service.authorize_product_read(
                db, self.actor, "products.update"
            )


    def test_product_read_rejects_inactive_employee(self):
        with Session(self.engine) as db:
            profile = db.get(Profile, self.actor.id)
            profile.status = "inactive"
            db.commit()

            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_read(
                    db, self.actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 403)


    def test_product_read_rejects_foreign_tenant(self):
        actor = SimpleNamespace(
            id=self.actor.id,
            business_id=self.b,
            role_id=self.actor.role_id,
            is_platform_admin=False,
            session_epoch=1,
        )

        with Session(self.engine) as db:
            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_read(
                    db, actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 403)


    def test_product_read_rejects_platform_admin(self):
        actor = SimpleNamespace(
            id=self.actor.id,
            business_id=self.a,
            role_id=self.actor.role_id,
            is_platform_admin=True,
        )

        with Session(self.engine) as db:
            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_read(
                    db, actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 403)


    def test_product_read_rejects_stale_session_epoch(self):
        with Session(self.engine) as db:
            profile = db.get(Profile, self.actor.id)
            profile.session_epoch += 1
            db.commit()

            for permission in ("products.create", "products.update"):
                with self.assertRaises(HTTPException) as denied:
                    product_service.authorize_product_read(
                        db, self.actor, permission
                    )
                self.assertEqual(denied.exception.status_code, 403)


    def test_product_read_rejects_missing_session_epoch(self):
        self.actor.session_epoch = None

        with Session(self.engine) as db:
            with self.assertRaises(HTTPException) as denied:
                product_service.authorize_product_read(
                    db, self.actor, "products.create"
                )
            self.assertEqual(denied.exception.status_code, 401)



if __name__ == "__main__":
    unittest.main()
