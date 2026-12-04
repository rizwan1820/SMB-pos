"""Rollback-contained category/customer service writes under guarded RLS."""

import os
from unittest.mock import patch

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.database.m0_test_guard import PROJECT_URL, load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS


def main() -> None:
    settings = load_test_settings()
    raw = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_runtime")
    os.environ["DATABASE_URL"] = raw
    os.environ["SUPABASE_URL"] = PROJECT_URL
    os.environ["SUPABASE_KEY"] = "synthetic-test-only"
    from app.auth.actor import resolve_actor
    from app.database.tenant_context import bind_verified_actor, tenant_session
    from app.schemas.category import CategoryCreate
    from app.schemas.customer import CustomerCreate
    from app.services import category_service, customer_service

    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        actors = []
        for profile_id, _, business_id, _ in ACCOUNTS:
            with Session(engine) as db:
                bind_verified_actor(db, profile_id)
                actor = resolve_actor(db, profile_id)
                if actor.business_id != business_id:
                    raise RuntimeError("Synthetic actor mismatch")
                actors.append(actor)
                db.rollback()
        with engine.connect() as conn:
            outer = conn.begin()
            factory = lambda: Session(bind=conn, join_transaction_mode="create_savepoint")
            bound = lambda actor: tenant_session(actor, factory)
            try:
                with patch.object(category_service, "tenant_session", bound), patch.object(customer_service, "tenant_session", bound):
                    category = category_service.create_category(CategoryCreate(name="M1.2 rollback probe"), actors[0])
                    customer = customer_service.create_customer(CustomerCreate(name="M1.2 rollback probe"), actors[0])
                    if category.business_id != actors[0].business_id or customer.business_id != actors[0].business_id:
                        raise RuntimeError("Service writer used wrong tenant")
                    if category.id not in {item.id for item in category_service.get_categories_for_business(actors[0])}:
                        raise RuntimeError("Committed category unavailable in outer test transaction")
                    if category_service.get_categories_for_business(actors[1]):
                        raise RuntimeError("Sibling actor saw category write")
                    if any(item.id == customer.id for item in customer_service.get_customers_for_business(actors[1])):
                        raise RuntimeError("Sibling actor saw customer write")
                category_id, customer_id = category.id, customer.id
            finally:
                outer.rollback()
        with engine.connect() as conn:
            conn.execute(text("SELECT set_config('app.actor_id', :actor, true)"), {"actor": str(actors[0].id)})
            conn.execute(text("SELECT set_config('app.business_id', :business, true)"), {"business": str(actors[0].business_id)})
            for table, row_id in (("categories", category_id), ("customers", customer_id)):
                if conn.execute(text(f"SELECT count(*) FROM public.{table} WHERE id=:id"), {"id": row_id}).scalar_one():
                    raise RuntimeError("Rollback-contained service write persisted")
            conn.rollback()
        print("PASS: guarded non-owner category/customer service commits, tenant isolation and outer rollback under RLS")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
