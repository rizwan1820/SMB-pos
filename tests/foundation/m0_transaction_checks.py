"""Synthetic PostgreSQL rollback, lock and pooled-context characterization."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import M0GuardError, load_test_settings, verify_connection
from tests.foundation.m0_two_tenant_fixture import BUSINESSES


ROLLBACK_ID = UUID("33333333-3333-4333-8333-333333333333")


def engine_for(raw_url: str, size: int):
    return create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                         connect_args={"sslmode": "require", "connect_timeout": 8},
                         pool_size=size, max_overflow=0)


def main() -> None:
    settings = load_test_settings()
    migrator = settings["M0_TEST_DATABASE_URL"]
    runtime = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(migrator, "smb_pos_m0_migrator")
    verify_connection(runtime, "smb_pos_m0_runtime")
    admin_engine = engine_for(migrator, 2)
    runtime_engine = engine_for(runtime, 1)
    try:
        with admin_engine.connect() as conn:
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "8f1e2d3c4b5a":
                raise M0GuardError("Unexpected migration revision")
            conn.rollback()
            conn.execute(text("INSERT INTO public.businesses (id,name,status,currency) VALUES (:id,'M0 rollback probe','active','PKR')"),
                         {"id": ROLLBACK_ID})
            conn.rollback()
            if conn.execute(text("SELECT count(*) FROM public.businesses WHERE id=:id"), {"id": ROLLBACK_ID}).scalar_one() != 0:
                raise M0GuardError("Rollback did not remove synthetic probe")
            conn.rollback()
        print("PASS: synthetic insert rolled back with no remaining row", flush=True)

        held = Event()
        release = Event()
        target = BUSINESSES[0][0]

        def holder():
            with admin_engine.connect() as conn:
                conn.execute(text("SELECT id FROM public.businesses WHERE id=:id FOR UPDATE"), {"id": target}).one()
                held.set()
                if not release.wait(45):
                    raise M0GuardError("Lock holder release timed out")
                conn.rollback()

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(holder)
            if not held.wait(45):
                raise M0GuardError("Lock holder did not acquire row")
            try:
                with admin_engine.connect() as conn:
                    conn.execute(text("SET LOCAL lock_timeout = '500ms'"))
                    try:
                        conn.execute(text("SELECT id FROM public.businesses WHERE id=:id FOR UPDATE"), {"id": target}).one()
                        raise M0GuardError("Concurrent lock unexpectedly succeeded")
                    except Exception as exc:
                        if isinstance(exc, M0GuardError):
                            raise
                        state = getattr(getattr(exc, "orig", exc), "sqlstate", None)
                        if state != "55P03":
                            raise M0GuardError(f"Unexpected concurrent lock result: {state or 'no SQLSTATE'}") from None
                    finally:
                        conn.rollback()
            finally:
                release.set()
                future.result(timeout=45)
        print("PASS: concurrent row lock timed out with SQLSTATE 55P03; holder rolled back", flush=True)

        with runtime_engine.connect() as conn:
            conn.execute(text("SELECT set_config('app.m0_tenant_id', :tenant, true)"),
                         {"tenant": str(BUSINESSES[0][0])})
            conn.rollback()
        with runtime_engine.connect() as conn:
            value = conn.execute(text("SELECT current_setting('app.m0_tenant_id', true)")).scalar_one()
            conn.rollback()
            if value not in (None, ""):
                raise M0GuardError("Transaction-local tenant marker leaked across pooled use")
        print("PASS: synthetic transaction-local marker did not leak across one reused pool connection", flush=True)
    finally:
        admin_engine.dispose()
        runtime_engine.dispose()


if __name__ == "__main__":
    main()
