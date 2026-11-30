"""Read-only timeout and schema diagnostics for the guarded test project."""

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection


def main() -> None:
    raw_url = load_test_settings()["M0_TEST_DATABASE_URL"]
    verify_connection(raw_url, "smb_pos_m0_migrator")
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            row = conn.execute(text("""SELECT
                current_setting('statement_timeout'),
                current_setting('idle_in_transaction_session_timeout'),
                current_setting('transaction_timeout'),
                (SELECT count(*) FROM information_schema.tables
                 WHERE table_schema='public' AND table_name IN ('alembic_version','businesses','stock_receipts'))""")).one()
            print(f"statement_timeout={row[0]} idle_in_transaction_timeout={row[1]} transaction_timeout={row[2]} app_table_count={row[3]}")
            conn.rollback()
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
