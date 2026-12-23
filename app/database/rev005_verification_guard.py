"""Restricted local REV-005 migration verification."""

import os
from sqlalchemy.engine import make_url

HOST = "127.0.0.1"
PORT = 55433
ROLE = "smb_pos_m0_migrator"

DATABASES = frozenset({
    "smb_pos_rev005_fresh",
    "smb_pos_rev005_upgrade",
})


class Rev005GuardError(RuntimeError):
    pass


def check_rev005_url(raw_url):
    if os.getenv("REV005_VERIFY_MODE") != "1":
        raise Rev005GuardError("Explicit REV005 verification mode required")

    if any(os.getenv(key) == "1" for key in (
        "LOCAL_BENCHMARK_MODE",
        "M0_TEST_MODE",
        "M0_RUNNER_TEST_MODE",
    )):
        raise Rev005GuardError("Conflicting database modes")

    try:
        url = make_url(raw_url)
    except Exception:
        raise Rev005GuardError("Invalid verification URL") from None

    if (
        url.drivername not in {"postgresql", "postgresql+psycopg"}
        or url.host != HOST
        or url.port != PORT
        or url.database not in DATABASES
        or url.username != ROLE
        or not url.password
        or url.query
    ):
        raise Rev005GuardError("Unapproved REV005 database target")

    return url


def verify_rev005_connection(connection, raw_url):
    url = check_rev005_url(raw_url)

    row = connection.exec_driver_sql("""
        SELECT current_database(), current_user,
               session_user, host(inet_server_addr()),
               inet_server_port(),
               current_setting('server_version_num')::integer,
               rolsuper, rolbypassrls, rolcreatedb,
               rolcreaterole, rolreplication,
               pg_get_userbyid(datdba)
        FROM pg_roles
        CROSS JOIN pg_database
        WHERE rolname = current_user
          AND datname = current_database()
    """).one()

    if (
        tuple(row[:5]) != (
            url.database, ROLE, ROLE, HOST, PORT
        )
        or row[5] // 10000 != 17
        or any(row[6:11])
        or row[11] != ROLE
    ):
        raise Rev005GuardError("Live database identity mismatch")

    connection.rollback()
