"""Guarded read-only transaction-local context probe on SMB-POS-TEST runtime."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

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
        parallel_engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                                        connect_args={"sslmode": "require", "connect_timeout": 8},
                                        poolclass=QueuePool, pool_size=2, max_overflow=0)
        try:
            barrier = Barrier(2, timeout=15)
            parallel_factory = sessionmaker(bind=parallel_engine)

            def check_parallel(account):
                actor_id, _, business_id, role_id = account
                sibling_business = next(row[2] for row in ACCOUNTS if row[2] != business_id)
                actor = Actor(actor_id, "Synthetic", business_id, role_id, "active", False,
                              datetime.now(timezone.utc))
                with tenant_session(actor, parallel_factory) as db:
                    if tuple(context(db)) != (str(actor_id), str(business_id)):
                        raise RuntimeError("Parallel service context mismatch")
                    barrier.wait()
                    if tuple(context(db)) != (str(actor_id), str(business_id)):
                        raise RuntimeError("Parallel service context changed")
                    if db.execute(text("SELECT count(*) FROM businesses WHERE id=:id"),
                                  {"id": business_id}).scalar_one() != 1:
                        raise RuntimeError("Parallel own business was hidden")
                    if db.execute(text("SELECT count(*) FROM businesses WHERE id=:id"),
                                  {"id": sibling_business}).scalar_one() != 0:
                        raise RuntimeError("Parallel sibling business was visible")
                    db.rollback()

            with ThreadPoolExecutor(max_workers=2) as workers:
                list(workers.map(check_parallel, ACCOUNTS))
        finally:
            parallel_engine.dispose()
        print("PASS: guarded non-owner actor-only and tenant context, commit/rollback rebind, A/B pooled reuse and parallel isolation")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
