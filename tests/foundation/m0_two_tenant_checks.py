"""Regression: a non-owner session without tenant context must see no tenant rows."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import M0GuardError, load_test_settings, verify_connection
from tests.foundation.m0_two_tenant_fixture import BUSINESSES


def engine_for(raw_url: str):
    return create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                         connect_args={"sslmode": "require", "connect_timeout": 8})


def main() -> int:
    settings = load_test_settings()
    migrator_url = settings["M0_TEST_DATABASE_URL"]
    runtime_url = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(migrator_url, "smb_pos_m0_migrator")
    verify_connection(runtime_url, "smb_pos_m0_runtime")
    migrator = engine_for(migrator_url)
    runtime = engine_for(runtime_url)
    try:
        with migrator.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            businesses = conn.execute(text("SELECT id, currency FROM public.businesses ORDER BY id")).all()
            roles = conn.execute(text("SELECT business_id FROM public.roles ORDER BY business_id")).all()
            profiles = conn.execute(text("SELECT business_id FROM public.profiles ORDER BY business_id")).all()
            conn.rollback()
        expected = {item[0] for item in BUSINESSES}
        if ({row[0] for row in businesses} != expected or len(roles) != 2 or len(profiles) != 2
                or any(row[1] != "PKR" for row in businesses)):
            raise M0GuardError("Synthetic two-tenant fixture mismatch")
        print("PASS fixture: two synthetic PKR businesses, roles and profiles", flush=True)

        with runtime.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            grants = conn.execute(text("""SELECT
                has_table_privilege(current_user, 'public.businesses', 'SELECT'),
                has_table_privilege(current_user, 'public.businesses', 'INSERT'),
                has_table_privilege(current_user, 'public.alembic_version', 'SELECT'),
                has_schema_privilege(current_user, 'public', 'CREATE')""")).one()
            rls = conn.execute(text("SELECT relrowsecurity FROM pg_class WHERE oid='public.businesses'::regclass")).scalar_one()
            visible = conn.execute(text("SELECT id FROM public.businesses ORDER BY id")).scalars().all()
            swapped = conn.execute(text("SELECT count(*) FROM public.businesses WHERE id=:id"),
                                   {"id": BUSINESSES[1][0]}).scalar_one()
            conn.rollback()
        if tuple(grants) != (True, False, False, False):
            raise M0GuardError("Runtime privilege boundary mismatch")
        print("PASS role: non-owner runtime has SELECT, no write/schema/Alembic grant", flush=True)
        if not rls or visible or swapped:
            print(f"FAIL TEN-03: RLS={bool(rls)}, no-context visible tenants={len(visible)}, cross-tenant ID visible={bool(swapped)}", flush=True)
            return 1
        print("PASS TEN-03 subset: no-context runtime denied all tenant rows and cross-tenant ID", flush=True)
        return 0
    finally:
        migrator.dispose()
        runtime.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
