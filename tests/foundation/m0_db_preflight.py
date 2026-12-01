"""Read-only migration preflight on the pinned disposable Supabase project."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import M0GuardError, load_test_settings, verify_connection


def main() -> None:
    settings = load_test_settings()
    for key, role, should_create in (
        ("M0_TEST_DATABASE_URL", "smb_pos_m0_migrator", True),
        ("M0_TEST_RUNTIME_DATABASE_URL", "smb_pos_m0_runtime", False),
    ):
        raw_url = settings.get(key, "")
        verify_connection(raw_url, role)
        engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                               connect_args={"sslmode": "require", "connect_timeout": 8})
        try:
            with engine.connect() as conn:
                conn.execute(text("SET TRANSACTION READ ONLY"))
                row = conn.execute(text("""SELECT
                    to_regclass('public.alembic_version') IS NOT NULL,
                    to_regclass('public.businesses') IS NOT NULL,
                    has_schema_privilege(current_user, 'public', 'USAGE'),
                    has_schema_privilege(current_user, 'public', 'CREATE')""")).one()
                if row[0] or row[1]:
                    raise M0GuardError("Test project already has application tables; stop before migration")
                if not row[2] or row[3] != should_create:
                    raise M0GuardError("Test schema privileges do not match the role boundary")
                conn.rollback()
                print(f"PASS {role}: empty application schema and expected schema privileges")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
