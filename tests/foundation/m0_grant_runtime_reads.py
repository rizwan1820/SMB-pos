"""Grant only synthetic-test read access to the non-owner runtime role."""

from psycopg import sql
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.base import Base
from app.database.m0_test_guard import M0GuardError, load_test_settings, verify_connection
import app.models  # noqa: F401


def main() -> None:
    raw_url = load_test_settings()["M0_TEST_DATABASE_URL"]
    verify_connection(raw_url, "smb_pos_m0_migrator")
    expected = set(Base.metadata.tables)
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.begin() as conn:
            identity = conn.execute(text("SELECT current_database(), current_user, current_setting('server_version')")).one()
            if identity[0] != "postgres" or identity[1] != "smb_pos_m0_migrator" or not identity[2].startswith("17."):
                raise M0GuardError("Grant target identity mismatch")
            if conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "8f1e2d3c4b5a":
                raise M0GuardError("Grant target is not at inspected migration head")
            rows = conn.execute(text("""SELECT c.relname, pg_get_userbyid(c.relowner)
                FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                WHERE n.nspname='public' AND c.relkind='r'""")).all()
            if {row[0] for row in rows} != expected | {"alembic_version"}:
                raise M0GuardError("Unexpected public table inventory")
            if any(owner != "smb_pos_m0_migrator" for name, owner in rows if name in expected):
                raise M0GuardError("Unexpected table owner")
            with conn.connection.driver_connection.cursor() as cursor:
                for name in sorted(expected):
                    cursor.execute(sql.SQL("GRANT SELECT ON TABLE {} TO {}").format(
                        sql.Identifier("public", name), sql.Identifier("smb_pos_m0_runtime")))
        print(f"PASS: runtime SELECT granted on {len(expected)} application tables; no DML or Alembic grant")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
