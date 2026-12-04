"""Read-only M1.3 guarded target, owner mapping and role-data preflight."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS


def main() -> None:
    settings = load_test_settings()
    raw = settings["M0_TEST_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_migrator")
    verify_connection(settings["M0_TEST_RUNTIME_DATABASE_URL"], "smb_pos_m0_runtime")
    engine = create_engine(make_url(raw).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "c83d4e5f6071":
                raise RuntimeError("M1.3 preflight requires exact M1.2 head")
            duplicate = conn.execute(text("""SELECT business_id,lower(name) FROM public.roles
                GROUP BY business_id,lower(name) HAVING count(*)>1 LIMIT 1""")).first()
            if duplicate:
                raise RuntimeError("Duplicate role names require owner-reviewed reconciliation")
            for actor_id, _, business_id, role_id in ACCOUNTS:
                row = conn.execute(text("""SELECT p.business_id,p.role_id,p.status,r.business_id,p.is_platform_admin
                    FROM public.profiles p JOIN public.roles r ON r.id=p.role_id
                    WHERE p.id=:actor_id"""), {"actor_id": actor_id}).one_or_none()
                if row != (business_id, role_id, "active", business_id, False):
                    raise RuntimeError("Owner-approved browser-test profile mapping mismatch")
                if conn.execute(text("""SELECT count(*) FROM public.roles
                    WHERE business_id=:business_id AND lower(name)='owner'"""),
                    {"business_id": business_id}).scalar_one() != 0:
                    raise RuntimeError("Existing Owner role requires review")
            conn.rollback()
    finally:
        engine.dispose()
    print("PASS: guarded M1.3 target at c83, non-owner runtime, unique role names and two non-platform owner mappings; dedicated roles required")


if __name__ == "__main__":
    main()
