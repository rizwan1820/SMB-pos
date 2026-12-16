"""Launch a local API pinned to the disposable test project only."""

import argparse
import getpass
import os

import uvicorn

from app.database.m0_test_guard import PROJECT_URL, load_test_settings, verify_connection


def local_port(value: str) -> int:
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Port must be an integer") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("Port must be between 1 and 65535")
    return port


def main() -> None:
    parser = argparse.ArgumentParser(description="Launch the guarded SMB-POS-TEST API on localhost")
    parser.add_argument("--port", type=local_port, default=8000)
    args = parser.parse_args()
    settings = load_test_settings()
    raw_url = settings.get("M0_TEST_RUNTIME_DATABASE_URL", "")
    identity = verify_connection(raw_url, "smb_pos_m0_runtime")
    key = getpass.getpass("SMB-POS-TEST publishable/anon key (hidden): ").strip()
    if not key:
        raise RuntimeError("Test project key is required")
    os.environ["DATABASE_URL"] = raw_url
    os.environ["SUPABASE_URL"] = PROJECT_URL
    os.environ["SUPABASE_KEY"] = key
    admin_key = getpass.getpass("SMB-POS-TEST server-only admin key for invitations (hidden; Enter to keep disabled): ").strip()
    if admin_key:
        os.environ["SUPABASE_ADMIN_KEY"] = admin_key
        os.environ["INVITE_REDIRECT_URL"] = "http://localhost:3000/accept-invite"
    else:
        os.environ.pop("SUPABASE_ADMIN_KEY", None)
        os.environ.pop("INVITE_REDIRECT_URL", None)
    os.environ["ENVIRONMENT"] = "development"
    os.environ["FRONTEND_URL"] = "http://localhost:3000"
    print(f"Starting localhost test API: {identity['role']} on {identity['database']} (PostgreSQL {identity['version']})")
    uvicorn.run("app.main:app", host="127.0.0.1", port=args.port, reload=False)


if __name__ == "__main__":
    main()
