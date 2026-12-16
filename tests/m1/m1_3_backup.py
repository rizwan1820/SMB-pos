"""Listed pre-M1.3 public archive on the guarded test project only."""

import os
import subprocess
from datetime import datetime, timezone

from sqlalchemy.engine import make_url

from app.database.m0_test_guard import M0GuardError, load_test_settings
from tests.m1.m1_2_backup import BACKUPS, BIN
from tests.m1.m1_3_preflight import main as preflight


def main() -> None:
    preflight()
    url = make_url(load_test_settings()["M0_TEST_DATABASE_URL"])
    dump, restore = BIN / "pg_dump.exe", BIN / "pg_restore.exe"
    if not dump.is_file() or not restore.is_file():
        raise M0GuardError("PostgreSQL 17 backup tools missing")
    BACKUPS.mkdir(parents=True, exist_ok=True)
    output = BACKUPS / f"smb-pos-test-pre-m1-3-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.dump"
    process_env = os.environ.copy()
    for key in ("PGSERVICE", "PGSERVICEFILE", "PGPASSFILE", "PGOPTIONS"):
        process_env.pop(key, None)
    process_env.update({"PGHOST": url.host or "", "PGPORT": str(url.port),
                        "PGUSER": url.username or "", "PGDATABASE": "postgres",
                        "PGPASSWORD": url.password or "", "PGSSLMODE": "require"})
    result = subprocess.run([str(dump), "--no-password", "--format=custom", "--schema=public",
                             "--no-owner", "--no-acl", f"--file={output}"],
                            env=process_env, capture_output=True, timeout=180)
    if result.returncode:
        output.unlink(missing_ok=True)
        raise M0GuardError(f"Guarded M1.3 pg_dump failed (exit {result.returncode})")
    listing = subprocess.run([str(restore), "--list", str(output)], capture_output=True, timeout=30)
    if listing.returncode or b"TABLE DATA public businesses" not in listing.stdout or b"TABLE DATA public profiles" not in listing.stdout:
        raise M0GuardError("M1.3 archive listing incomplete")
    print(f"PASS: guarded pre-M1.3 archive listed; {output.stat().st_size} bytes; isolated restore still required")


if __name__ == "__main__":
    main()
