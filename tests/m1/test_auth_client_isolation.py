"""TLS setup reuse must never reuse an authenticated HTTP/client session."""

from concurrent.futures import ThreadPoolExecutor
import ssl
from threading import Barrier, Lock
import unittest
from unittest.mock import patch

import httpx

from app.auth import supabase_auth


class AuthClientIsolationTests(unittest.TestCase):
    def test_concurrent_provider_requests_share_only_transport_not_cookies_or_tokens(self):
        barrier, lock = Barrier(2), Lock()
        seen = []
        ids = {"synthetic-a": "11111111-1111-4111-8111-111111111111",
               "synthetic-b": "22222222-2222-4222-8222-222222222222"}
        def provider(request):
            token = request.headers["Authorization"].removeprefix("Bearer ")
            with lock:
                seen.append((token, request.headers.get("cookie")))
                count = len(seen)
            if count <= 2:
                barrier.wait(timeout=5)
            return httpx.Response(200, json={"id": ids[token], "aud": "authenticated", "app_metadata": {}, "user_metadata": {}, "created_at": "2026-12-02T00:00:00Z"},
                                  headers={"Set-Cookie": f"provider_session={token}; Path=/"})
        transport = httpx.MockTransport(provider)
        with patch.object(supabase_auth, "SUPABASE_URL", "https://synthetic.invalid"), \
             patch.object(supabase_auth, "SUPABASE_KEY", "synthetic-test-only"), \
             patch.object(supabase_auth, "getproxies", return_value={}), \
             patch.object(supabase_auth, "_auth_transport", transport), \
             patch.object(transport, "close") as close_pool:
            first, second = supabase_auth.new_auth_client(), supabase_auth.new_auth_client()
            try:
                def verify(pair):
                    client, token = pair
                    return client.auth.get_user(token).user.id
                with ThreadPoolExecutor(max_workers=2) as pool:
                    results = list(pool.map(verify, [(first, "synthetic-a"), (second, "synthetic-b")]))
                self.assertEqual(results, list(ids.values()))
                self.assertTrue(all(cookie is None for _, cookie in seen))
                first.auth.get_user("synthetic-a")
                first.auth.close()
                close_pool.assert_not_called()
                second.auth.get_user("synthetic-b")
                self.assertEqual(seen[-2:], [("synthetic-a", "provider_session=synthetic-a"), ("synthetic-b", "provider_session=synthetic-b")])
                self.assertIs(first.auth._http_client._transport.transport, transport)
                self.assertIs(second.auth._http_client._transport.transport, transport)
            finally:
                first.auth.close()
                second.auth.close()
        transport.close()

    def test_proxy_configuration_does_not_use_the_direct_shared_pool(self):
        original = httpx.Client
        with patch.object(supabase_auth, "getproxies", return_value={"https": "http://proxy.invalid"}), \
             patch.object(httpx, "Client", wraps=original) as factory:
            client = supabase_auth.new_auth_client()
            try:
                self.assertIsNone(factory.call_args.kwargs["transport"])
                self.assertIs(factory.call_args.kwargs["verify"], supabase_auth._auth_tls_context)
            finally:
                client.auth.close()

    def test_request_clients_keep_headers_cookies_storage_and_sessions_private(self):
        # No network; exercise the installed SDK's actual request-local objects.
        with patch.object(supabase_auth, "SUPABASE_URL", "https://synthetic.invalid"), \
             patch.object(supabase_auth, "SUPABASE_KEY", "synthetic-test-only"):
            with ThreadPoolExecutor(max_workers=2) as pool:
                first, second = list(pool.map(lambda _: supabase_auth.new_auth_client(), range(2)))
        try:
            self.assertIsNot(first.auth, second.auth)
            self.assertIsNot(first.auth._http_client, second.auth._http_client)
            self.assertIsNot(first.auth._storage, second.auth._storage)
            first.auth._http_client.cookies.set("synthetic_cookie", "a")
            first.auth._http_client.headers["Authorization"] = "Bearer synthetic-a"
            first.auth._headers["Authorization"] = "Bearer synthetic-a"
            first.auth._storage.set_item("synthetic", "a")
            first.auth._in_memory_session = object()
            self.assertIsNone(second.auth._http_client.cookies.get("synthetic_cookie"))
            self.assertNotEqual(second.auth._http_client.headers.get("Authorization"), "Bearer synthetic-a")
            self.assertNotEqual(second.auth._headers.get("Authorization"), "Bearer synthetic-a")
            self.assertIsNone(second.auth._storage.get_item("synthetic"))
            self.assertIsNone(second.auth._in_memory_session)
            self.assertFalse(second.auth._auto_refresh_token)
            self.assertFalse(second.auth._persist_session)
            first.auth.close()
            self.assertFalse(second.auth._http_client.is_closed)
        finally:
            first.auth.close()
            second.auth.close()

    def test_tls_context_is_reused_with_certificate_and_hostname_validation(self):
        original_client = httpx.Client
        contexts = []
        def capture(**kwargs):
            contexts.append(kwargs.get("verify"))
            return original_client(**kwargs)
        with patch.object(supabase_auth, "SUPABASE_URL", "https://synthetic.invalid"), \
             patch.object(supabase_auth, "SUPABASE_KEY", "synthetic-test-only"), \
             patch.object(httpx, "Client", side_effect=capture):
            for _ in range(2):
                supabase_auth.new_auth_client().auth.close()
        self.assertEqual(len(contexts), 2)
        self.assertIs(contexts[0], contexts[1])
        self.assertEqual(contexts[0].verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(contexts[0].check_hostname)


if __name__ == "__main__":
    unittest.main()
