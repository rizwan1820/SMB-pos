"""Guarded DB-phase comparison only. No HTTP, provider, token or app-session writes."""
import argparse
from math import ceil
from statistics import median
from time import perf_counter
from unittest.mock import patch

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker


from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.m1.m1_scale_fixture import identifier


class ProbeError(RuntimeError):
    pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=10, choices=range(1, 31), metavar="1..30")
    parser.add_argument("--legacy", action="store_true", help="Use the separate service-owned read transaction")
    parser.add_argument("--verify-isolation", action="store_true", help="Only verify two-tenant read boundaries")
    args = parser.parse_args()
    raw = load_test_settings()["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_runtime")
    from app.auth.actor import resolve_actor
    from app.database import connection
    from app.database.tenant_context import bind_verified_actor
    from app.services import customer_service, product_service

    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"), pool_pre_ping=True,
                           pool_size=1, max_overflow=0, hide_parameters=True, connect_args={
                               "sslmode": "require", "connect_timeout": 8})
    @event.listens_for(engine, "connect")
    def read_only(driver_connection, _):
        driver_connection.read_only = True  # psycopg starts each transaction with BEGIN READ ONLY

    stats = []
    event.listen(engine, "checkout", lambda *_: stats.append("checkout"))
    event.listen(engine, "checkin", lambda *_: stats.append("checkin"))
    event.listen(engine, "before_cursor_execute", lambda *_: stats.append("sql"))
    factory = sessionmaker(engine)
    actor_id, business_id = identifier(0, "employee"), identifier(0, "business")
    cases = [
        ("products", product_service, "products", {"status": "active"}),
        ("customers", customer_service, "customers", {"active_only": True}),
        ("customer_search", customer_service, "customers", {"active_only": True, "search": "Synthetic"}),
    ]
    try:
        with engine.connect() as conn:
            if conn.exec_driver_sql("SHOW transaction_read_only").scalar_one() != "on":
                raise ProbeError("Read-only mode required")
        if args.verify_isolation:
            from app.models.product import Product
            from app.models.customer import Customer
            for tenant in (0, 1, 0):
                with factory() as db:
                    # A previous transaction on this one-connection pool must confer no access.
                    if any(db.query(model.id).first() for model in (Product, Customer)):
                        raise ProbeError("Missing-context read leaked rows")
                    uid = identifier(tenant, "employee")
                    bind_verified_actor(db, uid)
                    actor = resolve_actor(db, uid)
                    if actor.business_id != identifier(tenant, "business") or actor.is_platform_admin:
                        raise ProbeError("Unexpected scale actor")
                    for model, read_page in [(Product, product_service.products_in_transaction),
                                             (Customer, customer_service.customers_in_transaction)]:
                        other = identifier(1 - tenant, "business")
                        if db.query(model.id).filter(model.business_id == other).first():
                            raise ProbeError("Cross-tenant row visible")
                        rows = read_page(db, actor, limit=25, offset=25)
                        if len(rows) != 25 or any(row.business_id != actor.business_id for row in rows):
                            raise ProbeError("Page tenant mismatch")
            print("PASS: scoped pages, foreign-tenant denial, missing context and pooled reuse")
            return
        with patch.object(connection, "SessionLocal", factory):
            for label, service, resource, filters in cases:
                engine.dispose()
                times, budgets = [], set()
                for i in range(args.samples + 1):
                    stats.clear()
                    start = perf_counter()
                    with factory() as db:
                        bind_verified_actor(db, actor_id)
                        actor = resolve_actor(db, actor_id)
                        if actor.business_id != business_id or actor.is_platform_admin:
                            raise ProbeError("Unexpected scale actor")
                        if not args.legacy:
                            rows = getattr(service, resource + "_in_transaction")(db, actor, limit=25, offset=0, **filters)
                    if args.legacy:
                        rows = getattr(service, "get_" + resource + "_for_business")(actor, limit=25, offset=0, **filters)
                    elapsed = (perf_counter() - start) * 1000
                    if len(rows) != 25 or any(row.business_id != business_id for row in rows):
                        raise ProbeError("Unexpected fixture rows")
                    if stats.count("checkin") != stats.count("checkout"):
                        raise ProbeError("Connection leak")
                    budgets.add((stats.count("checkout"), stats.count("sql")))
                    if i:
                        times.append(elapsed)
                    else:
                        cold = elapsed
                print(label, "cold/p50/p95 ms", *(round(x) for x in
                      (cold, median(times), sorted(times)[ceil(.95 * len(times)) - 1])),
                      "checkout/sql", sorted(budgets), flush=True)
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except ProbeError as exc:
        raise SystemExit(f"BLOCKED: {exc}") from None
    except Exception as exc:
        raise SystemExit(f"BLOCKED: {type(exc).__name__}") from None
