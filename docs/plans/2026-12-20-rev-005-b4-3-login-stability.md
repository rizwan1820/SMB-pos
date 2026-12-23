# REV-005.B.4.3 Login stability

20 December 2026. FULL bounded implementation authorized by owner attached request; IN_PROGRESS.
Scope: connection timeouts/recycling; precise login error classification and safe cleanup/logging; login UI messages/duplicate lock; actual QueryProvider retirement lifecycle. Preserve actor/tenant/RLS/session/cookies, request-private clients and transport. No retries, dependencies, databases, migrations or environment edits.

Decisions: confirm credentials only from provider invalid_credentials code; preserve existing HTTP account denials; rate limit 429; transient provider/connectivity 503; unknown faults 500. Cookies remain after committed app registration only. Log only fixed stage/category/status (never exception text). Add connect_timeout=8, pool_timeout=10, pool_recycle=300; pre-ping/SSL unchanged. Recycling happens at checkout, not mid-transaction, and can add reconnect latency after five minutes; no benchmark or optimization authorized. Underlying idle disconnect cause remains a hypothesis.

Cache lifecycle: subscribe each actual provider client to session retirement; cancel/clear on event, unsubscribe only on effect cleanup. Do not clear on StrictMode effect cleanup. Workspace identity remains keyed. Existing supplier permission-loading correction retained.

Acceptance: mock success, invalid credentials, account denial, rate/network/checkout/disconnect/registration/uncertain commit/internal errors; no cookies on failure, no replay, manual recovery; actual StrictMode cache/permission isolation. Run M1/foundation/full Vitest/types/changed lint/syntax/whitespace. Guarded live recovery procedure is owner-run only; no live fault injection. Broader dependency/logout classification debt reported separately. Independent review/owner acceptance pending; no full REV-005.B completion claim.

## Execution evidence

Status REVIEW. M1 393 passed (18.352s); foundation 4 (0.025s); full Vitest 466 across 36 files (28.03s); TypeScript, modified-file lint, Python syntax and whitespace passed, all exit 0. Exact commands are in Desktop/REV-005/REV-005-B4.3-login-stability-report.md. Previous 382 backend = 378 M1 + 4 foundation; now 397 total. New tests: 15 backend, 13 frontend.

Live execution NOT RUN. Separate owner-only procedure: 2026-12-20-rev-005-b4-3-live-recovery.md. Existing authenticated_read provider-to-401 mapping remains a separately reported follow-up. Original idle interruption cause unknown. Actual-provider StrictMode/retirement tests pass without restoring clear-on-effect-cleanup. Owner acceptance and independent review pending.
