"""Guarded least-privilege grants on the two new test security tables only."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.m1.m1_guarded_security_migrate import NEW_HEAD


def main() -> None:
    raw_url = load_test_settings()["M0_TEST_DATABASE_URL"]
    verify_connection(raw_url, "smb_pos_m0_migrator")
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.begin() as conn:
            identity = conn.execute(text("SELECT current_database(), current_user")).one()
            if tuple(identity) != ("postgres", "smb_pos_m0_migrator"):
                raise RuntimeError("Unexpected grant target")
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != NEW_HEAD:
                raise RuntimeError("Security migration is not current")
            conn.execute(text("GRANT SELECT, INSERT ON public.revoked_access_tokens TO smb_pos_m0_runtime"))
            conn.execute(text("GRANT INSERT ON public.platform_admin_access_events TO smb_pos_m0_runtime"))
            rows = conn.execute(text("""
                SELECT
                    has_table_privilege('smb_pos_m0_runtime', 'public.revoked_access_tokens', 'SELECT'),
                    has_table_privilege('smb_pos_m0_runtime', 'public.revoked_access_tokens', 'INSERT'),
                    has_table_privilege('smb_pos_m0_runtime', 'public.revoked_access_tokens', 'UPDATE'),
                    has_table_privilege('smb_pos_m0_runtime', 'public.revoked_access_tokens', 'DELETE'),
                    has_table_privilege('smb_pos_m0_runtime', 'public.revoked_access_tokens', 'TRUNCATE'),
                    has_table_privilege('smb_pos_m0_runtime', 'public.platform_admin_access_events', 'INSERT'),
                    has_table_privilege('smb_pos_m0_runtime', 'public.platform_admin_access_events', 'SELECT'),
                    has_table_privilege('smb_pos_m0_runtime', 'public.platform_admin_access_events', 'UPDATE'),
                    has_table_privilege('smb_pos_m0_runtime', 'public.platform_admin_access_events', 'DELETE'),
                    has_table_privilege('smb_pos_m0_runtime', 'public.platform_admin_access_events', 'TRUNCATE')
            """)).one()
            if tuple(rows) != (True, True, False, False, False, True, False, False, False, False):
                raise RuntimeError("Runtime security-table grants exceed the approved boundary")
        print("PASS: test runtime has SELECT/INSERT revoked hashes, INSERT platform audit; no audit read or UPDATE/DELETE/TRUNCATE")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
