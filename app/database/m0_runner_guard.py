"""Fail-closed guard for the disposable GitHub Actions PostgreSQL service."""

import os
from ipaddress import ip_address

import psycopg
from sqlalchemy.engine import make_url


DATABASES = {"m0_upgrade", "m0_restore"}
ROLES = {"m0_migrator", "m0_runtime"}


class RunnerGuardError(RuntimeError):
    pass


def require_runner() -> None:
    if (os.getenv("M0_RUNNER_TEST_MODE") != "1" or
            os.getenv("GITHUB_ACTIONS") != "true" or
            os.getenv("RUNNER_OS") != "Linux"):
        raise RunnerGuardError("Disposable GitHub runner marker missing")
    if any(os.getenv(key) for key in ("M0_TEST_DATABASE_URL", "M0_TEST_RUNTIME_DATABASE_URL", "DATABASE_URL")):
        raise RunnerGuardError("External database configuration is forbidden in runner rehearsal")


def check_runner_url(raw_url: str, *, database: str, role: str) -> None:
    require_runner()
    if database not in DATABASES or role not in ROLES:
        raise RunnerGuardError("Unexpected runner database or role")
    try:
        url = make_url(raw_url)
    except Exception:
        raise RunnerGuardError("Invalid runner URL") from None
    if (url.drivername not in {"postgresql", "postgresql+psycopg"} or
            url.host != "127.0.0.1" or url.port != 55432 or
            url.database != database or url.username != role or
            url.password is not None or url.query):
        raise RunnerGuardError("Runner URL is not the exact disposable target")


def verify_runner(raw_url: str, *, database: str, role: str) -> None:
    check_runner_url(raw_url, database=database, role=role)
    try:
        with psycopg.connect(raw_url, connect_timeout=8, sslmode="disable") as conn:
            with conn.cursor() as cur:
                cur.execute("""SELECT current_database(), current_user,
                    current_setting('server_version_num')::integer,
                    inet_server_port(), inet_server_addr()::text,
                    rolsuper, rolbypassrls
                    FROM pg_roles WHERE rolname=current_user""")
                db, user, version, port, address, superuser, bypass = cur.fetchone()
                if not address:
                    raise RunnerGuardError("Live runner server address missing")
                # PostgreSQL inet text may include a network prefix (for example /32).
                server_ip = ip_address(address.split("/", 1)[0])
                if (db != database or user != role or version // 10000 != 17 or
                        port != 5432 or not server_ip.is_private or
                        superuser or bypass):
                    raise RunnerGuardError("Live runner database identity or role mismatch")
                conn.rollback()
    except RunnerGuardError:
        raise
    except Exception as exc:
        code = getattr(exc, "sqlstate", None)
        suffix = f" SQLSTATE={code}" if code else ""
        raise RunnerGuardError(f"Runner connection or identity check failed ({type(exc).__name__}{suffix})") from None


def runner_url(database: str, role: str = "m0_migrator") -> str:
    return f"postgresql://{role}@127.0.0.1:55432/{database}"
