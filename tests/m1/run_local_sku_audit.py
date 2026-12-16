"""Read-only owner-run high-watermark audit; never changes counters or SKUs."""
import json
import os
from getpass import getpass

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from app.database.local_benchmark_guard import MIGRATOR, verify_local_connection
from app.database.sku_migration_guard import audit_sku_counters


def main():
    for key in ("M0_TEST_MODE", "M0_RUNNER_TEST_MODE", "DATABASE_URL"):
        os.environ.pop(key, None)
    os.environ["LOCAL_BENCHMARK_MODE"] = "1"
    url = URL.create("postgresql+psycopg", username=MIGRATOR,
                     password=getpass("Guarded local migrator password: "), host="127.0.0.1",
                     port=55433, database="smb_pos_local_benchmark")
    verify_local_connection(url.render_as_string(hide_password=False), MIGRATOR)
    engine = create_engine(url, connect_args={"sslmode": "disable", "connect_timeout": 5})
    try:
        with engine.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            # Fail rather than silently report only RLS-visible businesses.
            conn.execute(text("SET LOCAL row_security = off"))
            revision = conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one()
            if revision not in {"c6b7c8d9e0f1", "d7c8d9e0f1a2"}:
                raise RuntimeError("Unexpected local benchmark revision")
            findings = [dict(row) for row in audit_sku_counters(conn)]
            print(json.dumps({"revision": revision, "candidate_businesses": findings}, default=str, indent=2))
            print("Read-only candidates, not proof of seed provenance. No counter reset authorized.")
            conn.rollback()
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
