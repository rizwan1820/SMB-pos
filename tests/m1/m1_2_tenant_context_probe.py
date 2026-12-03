"""Guarded read-only transaction-local context probe on SMB-POS-TEST runtime."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool

from app.database.m0_test_guard import load_test_settings, verify_connection
from app.auth.actor import Actor
from app.database.tenant_context import bind_derived_business, bind_verified_actor, tenant_session
from datetime import datetime, timezone
from tests.m1.link_test_profiles import ACCOUNTS


def context(db):
    return db.execute(text("SELECT nullif(current_setting('app.actor_id', true), ''), nullif(current_setting('app.business_id', true), '')")).one()


def main():
    settings = load_test_settings()
    raw_url = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(raw_url, "smb_pos_m0_runtime")
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8},
                           poolclass=QueuePool, pool_size=1, max_overflow=0)
    try:
        for actor, _, business, _ in ACCOUNTS:
            with Session(engine) as db:
                db.execute(text("SET TRANSACTION READ ONLY"))
                if tuple(context(db)) != (None, None):
                    raise RuntimeError("Pooled connection retained previous tenant context")
                bind_verified_actor(db, actor)
                if tuple(context(db)) != (str(actor), None):
                    raise RuntimeError("Actor-only bootstrap context mismatch")
                bind_derived_business(db, business)
                if tuple(context(db)) != (str(actor), str(business)):
                    raise RuntimeError("Bound tenant context mismatch")
                db.rollback()
                if tuple(context(db)) != (None, None):
                    raise RuntimeError("Rollback retained tenant context")
                db.rollback()
        with Session(engine) as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            if tuple(context(db)) != (None, None):
                raise RuntimeError("Final pooled checkout retained tenant context")
            db.rollback()
        factory = sessionmaker(bind=engine)
        for actor_id, _, business_id, role_id in ACCOUNTS:
            actor = Actor(actor_id, "Synthetic", business_id, role_id, "active", False,
                          datetime.now(timezone.utc))
            with tenant_session(actor, factory) as db:
                if tuple(context(db)) != (str(actor_id), str(business_id)):
                    raise RuntimeError("Service transaction did not bind actor and tenant")
                db.commit()
                if tuple(context(db)) != (str(actor_id), str(business_id)):
                    raise RuntimeError("Service post-commit transaction lost tenant context")
                db.rollback()
                if tuple(context(db)) != (str(actor_id), str(business_id)):
                    raise RuntimeError("Service post-rollback transaction lost tenant context")
                db.rollback()
            with Session(engine) as db:
                if tuple(context(db)) != (None, None):
                    raise RuntimeError("Service context leaked into pooled connection")
                db.rollback()
        print("PASS: guarded non-owner actor-only and tenant context, commit/rollback rebind, A/B pooled reuse")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
