"""Guarded backup before commercial-scale seeding and financial migration."""

import os
import subprocess
from datetime import datetime, timezone

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import (
    load_test_settings,
    verify_connection,
)
from tests.m1.m1_2_backup import BACKUPS, BIN


def main():
    raw = load_test_settings()["M0_TEST_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_migrator")

    url = make_url(raw)
    engine = create_engine(
        url.set(drivername="postgresql+psycopg"),
        connect_args={"sslmode": "require", "connect_timeout": 8},
        hide_parameters=True,
    )

    try:
        with engine.connect() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            db.execute(text("SET LOCAL row_security = off"))

            revision = db.scalar(text(
                "SELECT version_num FROM public.alembic_version"
            ))

            if revision != "e05f60718293":
                raise RuntimeError("Unexpected database revision")

            for table in ("businesses", "profiles", "products", "orders", "invoices"):
                count = db.scalar(text(
                    f"SELECT count(*) FROM public.{table}"
                ))
                print(f"{table}: {count}")

            db.rollback()
    finally:
        engine.dispose()

    BACKUPS.mkdir(parents=True, exist_ok=True)

    output = BACKUPS / (
        f"smb-pos-test-pre-performance-"
        f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.dump"
    )

    environment = os.environ.copy()

    for key in list(environment):
        if key.upper().startswith("PG"):
            environment.pop(key)

    environment.update({
        "PGHOST": url.host,
        "PGPORT": str(url.port),
        "PGUSER": url.username,
        "PGDATABASE": "postgres",
        "PGPASSWORD": url.password,
        "PGSSLMODE": "require",
        "PGCONNECT_TIMEOUT": "8",
    })

    result = subprocess.run(
        [
            str(BIN / "pg_dump.exe"),
            "--no-password",
            "--format=custom",
            "--schema=public",
            "--no-owner",
            "--no-acl",
            f"--file={output}",
        ],
        env=environment,
        capture_output=True,
        timeout=300,
    )

    if result.returncode:
        output.unlink(missing_ok=True)
        raise RuntimeError("Guarded backup failed")

    listing = subprocess.run(
        [str(BIN / "pg_restore.exe"), "--list", str(output)],
        capture_output=True,
        timeout=30,
    )

    required = (
        "businesses", "profiles", "products",
        "orders", "invoices", "inventory_movements",
        "alembic_version",
    )

    if listing.returncode or any(
        f"TABLE DATA public {table} ".encode() not in listing.stdout
        for table in required
    ):
        raise RuntimeError("Backup archive verification failed")

    if output.stat().st_size < 1000:
        raise RuntimeError("Backup unexpectedly small")

    print(f"PASS: Backup created and archive listing verified")
    print(f"File: {output.name}")
    print(f"Size: {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
