import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.services.product_service import resolve_product_attributes


class CatalogueLookupTests(unittest.TestCase):
    def setUp(self):
        self.tenant_a = uuid4()
        self.tenant_b = uuid4()
        self.actor = SimpleNamespace(
            business_id=self.tenant_a,
            is_platform_admin=False,
        )
        self.db = MagicMock()

    def test_rejects_unknown_resource(self):
        with self.assertRaises(HTTPException) as error:
            resolve_product_attributes(
                self.db, self.actor, "unknown", [uuid4()]
            )
        self.assertEqual(error.exception.status_code, 422)
        self.db.query.assert_not_called()

    def test_rejects_empty_ids(self):
        with self.assertRaises(HTTPException) as error:
            resolve_product_attributes(
                self.db, self.actor, "brands", []
            )
        self.assertEqual(error.exception.status_code, 422)
        self.db.query.assert_not_called()

    def test_rejects_more_than_one_hundred_ids(self):
        with self.assertRaises(HTTPException) as error:
            resolve_product_attributes(
                self.db, self.actor, "brands",
                [uuid4() for _ in range(101)],
            )
        self.assertEqual(error.exception.status_code, 422)
        self.db.query.assert_not_called()

    def test_rejects_platform_actor(self):
        self.actor.is_platform_admin = True
        with self.assertRaises(HTTPException) as error:
            resolve_product_attributes(
                self.db, self.actor, "brands", [uuid4()]
            )
        self.assertEqual(error.exception.status_code, 403)
        self.db.query.assert_not_called()

    def test_tenant_isolation_and_archived_lookup(self):
        engine = create_engine("sqlite:///:memory:")
        own_id = uuid4()
        archived_id = uuid4()
        foreign_id = uuid4()
        missing_id = uuid4()

        try:
            with engine.begin() as conn:
                conn.exec_driver_sql("""
                    CREATE TABLE brands (
                        id CHAR(32) PRIMARY KEY,
                        business_id CHAR(32) NOT NULL,
                        name VARCHAR(100) NOT NULL,
                        status VARCHAR(20) NOT NULL
                    )
                """)

                for record in [
                    (own_id, self.tenant_a, "Own brand", "active"),
                    (archived_id, self.tenant_a, "Old brand", "archived"),
                    (foreign_id, self.tenant_b, "Foreign brand", "active"),
                ]:
                    conn.exec_driver_sql(
                        "INSERT INTO brands VALUES (?, ?, ?, ?)",
                        (record[0].hex, record[1].hex,
                         record[2], record[3]),
                    )

            with Session(engine) as db:
                result = resolve_product_attributes(
                    db, self.actor, "brands",
                    [own_id, archived_id, foreign_id, missing_id],
                )

                records = {
                    str(row["id"]): row for row in result
                }

                self.assertEqual(
                    set(records), {str(own_id), str(archived_id)}
                )
                self.assertEqual(
                    records[str(own_id)]["name"], "Own brand"
                )
                self.assertEqual(
                    records[str(archived_id)]["status"], "archived"
                )
        finally:
            engine.dispose()
