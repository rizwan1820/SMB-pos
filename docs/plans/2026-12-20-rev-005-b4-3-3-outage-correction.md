# REV-005.B.4.3.3 authenticated-read outages

20 December 2026. FULL bounded correction explicitly authorized by owner; IN_PROGRESS.
Reuse login provider/network/DB failure policy in a shared authentication helper.
Authenticate before yield; preserve downstream exception identity, transaction
ownership, cleanup, revocation, actor/tenant resolution and 403 denials. No retries.
AppLayout: quarantine on temporary/unexpected verification failures, clear nested
caches through existing retirement, manual retry only after failure, bounded
verification wait, stale request/cookie/transition guards and definitive redirects.
Keep existing independent /me fallback for initial dashboard bootstrap failure.
No unrelated supplier work, live access, migrations, dependencies or independent review.
Regression: mocked provider/DB errors, post-yield exceptions, outage/retry, revoked
sessions, cross-tab and delayed reads; full M1/foundation/Vitest/types/modified lint.
Baseline 393 M1 + 4 foundation = 397 backend; 466 frontend.

Status REVIEW: 402 M1 + 4 foundation, 475 Vitest; types, modified lint, syntax and whitespace all passed. Full evidence: Desktop/REV-005/REV-005-B4.3.3-outage-correction.md. No live work or independent review.
