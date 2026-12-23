import atexit
import os
from urllib.request import getproxies

import httpx
from dotenv import load_dotenv
from supabase import ClientOptions, create_client


if os.getenv("LOCAL_BENCHMARK_MODE") == "1":
    from app.database.local_benchmark_guard import validate_local_auth

    validate_local_auth()
else:
    load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Only certificate configuration and socket pools are process-wide. Neither
# HTTPTransport nor this adapter has cookies, Authorization headers or Auth state.
_auth_tls_context = httpx.create_ssl_context()
_auth_transport = httpx.HTTPTransport(verify=_auth_tls_context, http2=True)
atexit.register(_auth_transport.close)


class _BorrowedAuthTransport(httpx.BaseTransport):
    def __init__(self, transport):
        self.transport = transport

    def handle_request(self, request):
        return self.transport.handle_request(request)

    def close(self):
        # A request-private client's close must not close another request's pool.
        # The process owns the pool and closes it at shutdown.
        pass

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)


def _new_client(key: str):
    """Borrow sockets, never an authenticated HTTP or Supabase client."""
    # Preserve HTTPX's environment/system-proxy routing when configured. In that
    # case only TLS configuration is reused; do not bypass a proxy to save time.
    use_proxy = any(scheme != "no" for scheme in getproxies())
    transport = None if use_proxy else _BorrowedAuthTransport(_auth_transport)
    http = httpx.Client(
        verify=_auth_tls_context,
        transport=transport,
        follow_redirects=True,
        http2=True,
    )
    try:
        return create_client(
            SUPABASE_URL,
            key,
            options=ClientOptions(auto_refresh_token=False, persist_session=False, httpx_client=http),
        )
    except Exception:
        http.close()
        raise


def new_auth_client():
    return _new_client(SUPABASE_KEY)


def new_admin_auth_client():
    """Use a separate server-only key for invitation administration."""
    key = os.getenv("SUPABASE_ADMIN_KEY")
    if not key:
        raise RuntimeError("Invitation administration is not configured")
    return _new_client(key)
