"""Fail-closed connection checks for the disposable M0 Supabase project."""

from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url


PROJECT_REF = "xpxgiwexmvjwgqamadnq"
PROJECT_URL = f"https://{PROJECT_REF}.supabase.co"
ALLOWED_ROLES = {"smb_pos_m0_migrator", "smb_pos_m0_runtime"}
TEST_ENV = Path(__file__).resolve().parents[2] / ".env.test"


class M0GuardError(RuntimeError):
    pass


def load_test_settings() -> dict[str, str]:
    if not TEST_ENV.is_file():
        raise M0GuardError("Missing private .env.test")
    settings = {key: (value or "") for key, value in dotenv_values(TEST_ENV).items()}
    if settings.get("M0_TEST_PROJECT_REF") != PROJECT_REF or settings.get("M0_TEST_PROJECT_URL") != PROJECT_URL:
        raise M0GuardError("Test project identity mismatch")
    if settings.get("M0_TEST_CONFIRM_PROJECT_REF") != PROJECT_REF:
        raise M0GuardError("Test project confirmation missing")
    return settings


def check_url(raw_url: str, expected_role: str) -> str:
    if expected_role not in ALLOWED_ROLES or not raw_url:
        raise M0GuardError("Missing or invalid test connection")
    try:
        url = make_url(raw_url)
    except Exception:
        raise M0GuardError("Invalid test connection URL") from None
    if url.drivername not in {"postgresql", "postgresql+psycopg", "postgresql+psycopg2"}:
        raise M0GuardError("Test connection must use PostgreSQL")
    if url.database != "postgres" or url.port != 5432:
        raise M0GuardError("Unexpected test database or port")
    host = (url.host or "").lower()
    direct = host == f"db.{PROJECT_REF}.supabase.co" and url.username == expected_role
    pooled = host.endswith(".pooler.supabase.com") and url.username == f"{expected_role}.{PROJECT_REF}"
    if not (direct or pooled):
        raise M0GuardError("Unexpected test project host or role")
    if not url.password or url.password.startswith("CHANGE_ME_"):
        raise M0GuardError("Missing test password")
    if url.query.get("sslmode", "require") not in {"require", "verify-ca", "verify-full"}:
        raise M0GuardError("TLS is required")
    return "direct" if direct else "session-pooler"


def verify_connection(raw_url: str, expected_role: str) -> dict[str, str]:
    mode = check_url(raw_url, expected_role)
    engine = None
    try:
        engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"), connect_args={"sslmode": "require", "connect_timeout": 8}, pool_pre_ping=True)
        with engine.connect() as conn:
            row = conn.execute(text("""SELECT current_database(), current_user,
                current_setting('server_version'), inet_server_port(),
                (SELECT rolsuper FROM pg_roles WHERE rolname = current_user),
                (SELECT rolbypassrls FROM pg_roles WHERE rolname = current_user)""")).one()
            database, role, version, port, superuser, bypass = row
            if database != "postgres" or role != expected_role or not version.startswith("17."):
                raise M0GuardError("Live test database identity mismatch")
            if superuser or bypass:
                raise M0GuardError("Test role has elevated privileges")
            if port != 5432:
                raise M0GuardError("Unexpected live database port")
            conn.rollback()
            return {"mode": mode, "database": database, "role": role, "version": version}
    except M0GuardError:
        raise
    except Exception as exc:
        detail = str(exc).lower()
        sqlstate = getattr(getattr(exc, "orig", exc), "sqlstate", None)
        if "password authentication failed" in detail or "invalid_password" in detail:
            reason = "Test role password authentication failed"
        elif "timeout" in detail or "connection refused" in detail or "could not connect" in detail:
            reason = "Test database endpoint is unreachable"
        elif "permission denied" in detail:
            reason = "Test role lacks required connection privileges"
        else:
            reason = "Test connection or identity verification failed"
        suffix = f" (SQLSTATE {sqlstate})" if sqlstate else ""
        raise M0GuardError(reason + suffix) from None
    finally:
        if engine is not None:
            engine.dispose()


def main() -> int:
    role = "configuration"
    try:
        settings = load_test_settings()
        for key, role in (
            ("M0_TEST_DATABASE_URL", "smb_pos_m0_migrator"),
            ("M0_TEST_RUNTIME_DATABASE_URL", "smb_pos_m0_runtime"),
        ):
            result = verify_connection(settings.get(key, ""), role)
            print(f"PASS {role}: {result['mode']}, PostgreSQL {result['version']}, database {result['database']}")
        return 0
    except M0GuardError as exc:
        print(f"BLOCKED {role}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
