import os
from getpass import getpass

import uvicorn
from sqlalchemy.engine import URL

from app.database.local_benchmark_guard import (
    RUNTIME,
    AUTH_URL,
    validate_local_auth,
    verify_local_connection,
)


def main():
    password = getpass("Local runtime password: ")
    auth_key = getpass("Supabase TEST publishable/anon key: ").strip()

    url = URL.create(
        "postgresql+psycopg",
        username=RUNTIME,
        password=password,
        host="127.0.0.1",
        port=55433,
        database="smb_pos_local_benchmark",
    )

    for key in (
        "M0_TEST_MODE",
        "M0_RUNNER_TEST_MODE",
        "DATABASE_URL",
        "M0_TEST_DATABASE_URL",
        "M0_TEST_RUNTIME_DATABASE_URL",
        "LOCAL_BENCHMARK_MIGRATOR_URL",
    ):
        os.environ.pop(key, None)

    os.environ["LOCAL_BENCHMARK_MODE"] = "1"
    os.environ["LOCAL_BENCHMARK_RUNTIME_URL"] = (
        url.render_as_string(hide_password=False)
    )

    os.environ["SUPABASE_URL"] = AUTH_URL

    os.environ["SUPABASE_KEY"] = auth_key
    os.environ["SUPABASE_ADMIN_KEY"] = ""
    os.environ["INVITE_REDIRECT_URL"] = ""
    os.environ["ENVIRONMENT"] = "development"
    os.environ["FRONTEND_URL"] = "http://localhost:3000"

    validate_local_auth()
    verify_local_connection(
        os.environ["LOCAL_BENCHMARK_RUNTIME_URL"],
        RUNTIME,
    )

    print("\n=== LOCAL BENCHMARK BACKEND ===")
    print("Database: 127.0.0.1:55433")
    print("Authentication: Supabase TEST project")
    print("Admin Auth: Disabled")
    print("API: http://localhost:8000\n")

    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
    )


if __name__ == "__main__":
    main()
