"""Read-only ownership, grant and RLS inventory for the M0 schema."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.base import Base
from app.database.m0_test_guard import M0GuardError, load_test_settings, verify_connection
import app.models  # noqa: F401 - register model tables


def audit() -> None:
    raw_url = load_test_settings()["M0_TEST_DATABASE_URL"]
    verify_connection(raw_url, "smb_pos_m0_migrator")
    expected = set(Base.metadata.tables)
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            recorded = conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one()
            rows = conn.execute(text("""SELECT c.relname, pg_get_userbyid(c.relowner), c.relrowsecurity,
                has_table_privilege('smb_pos_m0_runtime', c.oid, 'SELECT')
                FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                WHERE n.nspname='public' AND c.relkind='r' ORDER BY c.relname""")).all()
            names = {row[0] for row in rows}
            if recorded != "8f1e2d3c4b5a" or names != expected | {"alembic_version"}:
                raise M0GuardError("Unexpected test schema inventory or Alembic revision")
            wrong_owner = [row[0] for row in rows if row[0] in expected and row[1] != "smb_pos_m0_migrator"]
            if wrong_owner:
                raise M0GuardError("Application tables have an unexpected owner")
            app_rows = [row for row in rows if row[0] in expected]
            print(f"PASS schema inventory: {len(app_rows)} application tables, head {recorded}, migrator ownership")
            print(f"RLS enabled: {sum(bool(row[2]) for row in app_rows)}/{len(app_rows)} application tables")
            print(f"Runtime SELECT grants: {sum(bool(row[3]) for row in app_rows)}/{len(app_rows)} application tables")
            conn.rollback()
    finally:
        engine.dispose()


if __name__ == "__main__":
    audit()
