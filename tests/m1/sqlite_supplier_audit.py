"""Transactional supplier audit fixture for SQLite tests only."""

import json
from uuid import uuid4
from unittest.mock import patch

from sqlalchemy import text

from app.services import supplier_service
from app.services import supplier_category_service


def install_supplier_audit(test_case, engine):
    if engine.dialect.name != "sqlite":
        raise ValueError("Audit fixture requires SQLite")

    with engine.begin() as connection:
        connection.execute(text("""
            CREATE TABLE admin_audit_events (
                id TEXT PRIMARY KEY,
                business_id TEXT NOT NULL,
                actor_id TEXT NOT NULL,
                action TEXT NOT NULL,
                target_id TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """))

    def write_audit(db, actor, action, target_id, details):
        if db.get_bind() is not engine:
            raise RuntimeError("Unexpected audit fixture database")

        db.execute(text("""
            INSERT INTO admin_audit_events
                (id, business_id, actor_id, action, target_id, details)
            VALUES
                (:id, :business_id, :actor_id, :action, :target_id, :details)
        """), {
            "id": str(uuid4()),
            "business_id": str(actor.business_id),
            "actor_id": str(actor.id),
            "action": action,
            "target_id": str(target_id),
            "details": json.dumps(details, sort_keys=True),
        })

    for module in (supplier_service, supplier_category_service):
        test_case.enterContext(
            patch.object(module, "audit_admin", side_effect=write_audit)
        )


def read_supplier_audit(db):
    rows = db.execute(text("""
        SELECT business_id, actor_id, action, target_id, details
        FROM admin_audit_events
        ORDER BY rowid
    """)).mappings().all()

    return [
        {**dict(row), "details": json.loads(row["details"])}
        for row in rows
    ]
