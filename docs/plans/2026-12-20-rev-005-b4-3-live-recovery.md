# B.4.3 - owner-run guarded live recovery procedure

NOT EXECUTED. Requires owner approval for normal synthetic login/session writes.
No fault injection, connection termination, production access or migrations are authorized.

1. Run `.\.venv\Scripts\python.exe -m app.database.m0_test_guard` from the repository.
   Stop on any failed pinned-project, PostgreSQL-version or restricted-role check.
2. Launch only an isolated test backend using the bootstrap below. Do not run an
   ordinary backend that could load production database/Auth configuration.
   Keep `.env.test` unchanged. Use a separate browser profile: cookies are shared
   across localhost ports. Configure a separate frontend process for port 3001
   and `NEXT_PUBLIC_API_URL=http://localhost:8001` using process variables only.
3. Log in with an approved synthetic identity, verify its tenant, then log out.
   Leave the same backend process idle beyond 300 seconds and manually log in
   again; repeat after the previously problematic idle interval. Do not restart
   between observations. Record only HTTP status and sanitized stage/status logs.
4. Wrong passwords must return 401; unavailable accounts must retain their denial.
   Failed registration must issue no auth cookies. Do not deliberately trigger
   provider rate limits; automated mocks cover that case.
5. If a connectivity failure occurs naturally, expect sanitized 503/no new cookies.
   After recovery make one manual login attempt. Never replay a registration
   transaction or infer rollback from a timeout: an uncertain commit can leave
   an expiring server session without browser cookies.
6. Deliberate network interruption or connection termination requires separate
   explicit owner approval and a recovery plan. No such command is supplied.
   If no failure occurs, report idle behavior only; live disconnect/uncertain
   commit recovery remains NOT RUN.

Guarded test backend bootstrap (PowerShell, repository root; not executed here):

```powershell
@'
import os
from app.database.m0_test_guard import load_test_settings, verify_connection, PROJECT_URL
settings = load_test_settings()
verify_connection(settings.get("M0_TEST_RUNTIME_DATABASE_URL", ""), "smb_pos_m0_runtime")
if settings.get("SUPABASE_URL") != PROJECT_URL or not settings.get("SUPABASE_KEY"):
    raise RuntimeError("Approved test Auth configuration required")
os.environ.update({
    "LOCAL_BENCHMARK_MODE": "0",
    "DATABASE_URL": settings["M0_TEST_RUNTIME_DATABASE_URL"],
    "SUPABASE_URL": PROJECT_URL,
    "SUPABASE_KEY": settings["SUPABASE_KEY"],
    "SUPABASE_ADMIN_KEY": "",
    "ENVIRONMENT": "development",
    "FRONTEND_URL": "http://localhost:3001",
    "MASTER_DATA_FINGERPRINT_SECRET": settings.get("MASTER_DATA_FINGERPRINT_SECRET", ""),
})
import uvicorn
uvicorn.run("app.main:app", host="127.0.0.1", port=8001, reload=False)
'@ | .\.venv\Scripts\python.exe -
```

This sets process configuration before importing the app, preserves guards/TLS
and prints no credentials. The procedure itself has not been live-verified.
