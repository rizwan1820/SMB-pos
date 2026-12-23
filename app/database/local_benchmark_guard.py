"""Fail-closed guard for the isolated native PostgreSQL benchmark."""

import base64
import json
import os
import re

import psycopg
from sqlalchemy.engine import make_url


HOST = "127.0.0.1"
PORT = 55433
DATABASE = "smb_pos_local_benchmark"

MIGRATOR = "smb_pos_m0_migrator"
RUNTIME = "smb_pos_m0_runtime"
AUTH_PROJECT = "xpxgiwexmvjwgqamadnq"
AUTH_URL = f"https://{AUTH_PROJECT}.supabase.co"


class LocalBenchmarkError(RuntimeError):
    pass


def require_local_mode() -> None:
    if os.getenv("LOCAL_BENCHMARK_MODE") != "1":
        raise LocalBenchmarkError("Explicit local benchmark mode required")

    if any(os.getenv(key) == "1" for key in (
        "M0_TEST_MODE", "M0_RUNNER_TEST_MODE"
    )):
        raise LocalBenchmarkError("Conflicting database modes")


def validate_local_auth() -> None:
    """Classify public configuration before client creation; never verify user tokens.

    Opaque publishable keys cannot prove project ownership offline. Pin the
    destination; Supabase remains responsible for accepting the key. Decoded
    legacy claims are a configuration check, not signature verification.
    """
    require_local_mode()
    if os.getenv("SUPABASE_URL") != AUTH_URL:
        raise LocalBenchmarkError("Unexpected benchmark Auth project")
    if os.getenv("SUPABASE_ADMIN_KEY"):
        raise LocalBenchmarkError("Admin Auth disabled in local benchmark mode")
    key = os.getenv("SUPABASE_KEY", "")
    if not key or len(key) > 4096:
        raise LocalBenchmarkError("Benchmark public Auth key required")
    if re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", key):
        return
    try:
        parts = key.split(".")
        if len(parts) != 3 or any(not re.fullmatch(r"[A-Za-z0-9_-]+", part) for part in parts):
            raise ValueError()
        decoded = [base64.b64decode(part + "=" * (-len(part) % 4), altchars=b"-_", validate=True)
                   for part in parts]
        header, claims = (json.loads(part) for part in decoded[:2])
        if (not isinstance(header, dict) or not isinstance(claims, dict)
                or header.get("alg") != "HS256" or header.get("typ") != "JWT"
                or claims.get("role") != "anon" or claims.get("ref") != AUTH_PROJECT):
            raise ValueError()
    except (ValueError, TypeError, UnicodeError):
        raise LocalBenchmarkError("Only TEST publishable or legacy anon Auth keys are allowed") from None


def check_local_url(raw_url: str, role: str):
    require_local_mode()

    if role not in {MIGRATOR, RUNTIME}:
        raise LocalBenchmarkError("Unapproved benchmark role")

    try:
        url = make_url(raw_url)
    except Exception:
        raise LocalBenchmarkError("Invalid benchmark URL") from None

    if (
        url.drivername not in {"postgresql", "postgresql+psycopg"}
        or url.host != HOST
        or url.port != PORT
        or url.database != DATABASE
        or url.username != role
        or not url.password
        or url.query
    ):
        raise LocalBenchmarkError("Unexpected local benchmark target")

    return url


def verify_local_connection(raw_url: str, role: str) -> None:
    url = check_local_url(raw_url, role)

    try:
        with psycopg.connect(
            host=HOST,
            port=PORT,
            dbname=DATABASE,
            user=role,
            password=url.password,
            sslmode="disable",
            connect_timeout=5,
        ) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT current_database(), current_user,
                           host(inet_server_addr()),
                           inet_server_port(),
                           current_setting('server_version_num')::integer,
                           rolsuper, rolbypassrls,
                           rolcreatedb, rolcreaterole,
                           rolreplication
                    FROM pg_roles
                    WHERE rolname = current_user
                """)

                row = cur.fetchone()

                if (
                    row is None
                    or row[:4] != (DATABASE, role, HOST, PORT)
                    or row[4] // 10000 != 17
                    or any(row[5:])
                ):
                    raise LocalBenchmarkError(
                        "Live database identity or privileges mismatch"
                    )

                cur.execute("""
                    SELECT pg_get_userbyid(datdba)
                    FROM pg_database
                    WHERE datname = current_database()
                """)

                if cur.fetchone() != (MIGRATOR,):
                    raise LocalBenchmarkError(
                        "Unexpected database owner"
                    )

                if role == RUNTIME:
                    cur.execute("""
                        SELECT
                            has_database_privilege(
                                current_user,current_database(),'CREATE'
                            ),
                            has_schema_privilege(
                                current_user,'public','CREATE'
                            ),
                            pg_has_role(current_user,%s,'MEMBER')
                    """, (MIGRATOR,))

                    if cur.fetchone() != (False, False, False):
                        raise LocalBenchmarkError(
                            "Runtime role has elevated privileges"
                        )

            conn.rollback()

    except LocalBenchmarkError:
        raise
    except Exception:
        raise LocalBenchmarkError(
            "Local database connection verification failed"
        ) from None
