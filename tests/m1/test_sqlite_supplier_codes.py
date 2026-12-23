"""Fixture isolation and unchanged SQLite supplier constraints."""
from types import SimpleNamespace
from unittest import TestCase
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from tests.m1.sqlite_supplier_codes import install_supplier_codes


class SQLiteSupplierCodeTests(TestCase):
    def engine(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Supplier.__table__.create(engine)
        return engine

    def test_engine_scope_and_cleanup_preserve_not_null(self):
        engine, other = self.engine(), self.engine()
        cleanup = install_supplier_codes(engine)
        try:
            with Session(engine) as db:
                rows = [Supplier(business_id=uuid4(), name="Synthetic") for _ in range(2)]
                db.add_all(rows)
                db.flush()
                self.assertEqual([row.supplier_code for row in rows], ["SUP-000001", "SUP-000002"])
            with Session(other) as db:
                db.add(Supplier(business_id=uuid4(), name="Unconfigured"))
                with self.assertRaises(IntegrityError):
                    db.flush()
        finally:
            cleanup()
        with Session(engine) as db:
            db.add(Supplier(business_id=uuid4(), name="After cleanup"))
            with self.assertRaises(IntegrityError):
                db.flush()

    def test_explicit_codes_and_tenant_unique_constraint_preserved(self):
        engine = self.engine()
        self.addCleanup(install_supplier_codes(engine))
        tenant = uuid4()
        with Session(engine) as db:
            db.add_all([
                Supplier(business_id=business, name="Synthetic", supplier_code="SUP-000777")
                for business in (tenant, uuid4())
            ])
            db.commit()
            db.add(Supplier(business_id=tenant, name="Duplicate", supplier_code="SUP-000777"))
            with self.assertRaises(IntegrityError):
                db.flush()

    def test_postgresql_installation_rejected(self):
        with self.assertRaisesRegex(ValueError, "SQLite"):
            install_supplier_codes(SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
