# M1.1 reviewed commit manifest candidate — 2 December 2026

**Closeout update:** Fresh independent review found one S1 logout false-success edge case. It was corrected; narrow independent re-review APPROVED, with 30/30 synthetic M1 tests PASS. Include `.github/workflows/m0-ci.yml` and `tests/m1/m1_runner_migration.py` in the proposed M1.1 commit. Exclude `tests/m1/m1_2_readiness_audit.py` with the M1.2 draft. The existing PREPARED language below predates this review; CI execution and owner Git approval remain pending. Nothing is staged.

Status: PREPARED, not independently reviewed or staged. Baseline `585a579`, branch `codex/m1-1-identity-tenant-cache`. Commit requires explicit owner approval under WF-05 after the gates below. This is an exact review allowlist, not a command to stage every dirty file.

## Proposed M1.1 paths

`app/auth/actor.py`, `app/auth/dependencies.py`, `app/auth/permissions.py`, `app/auth/platform_audit.py`, `app/auth/session_revocation.py`, `app/auth/supabase_auth.py`, `app/routes/users.py`, `app/services/report_service.py`, `app/services/stock_receipt_service.py`, `app/services/user_service.py`, `migrations/versions/a61b2c3d4e5f_add_session_revocation_and_platform_audit.py`.

`frontend/app/(app)/admin/businesses/page.tsx`, `frontend/app/(app)/customers/_lib/customer-api.ts`, `frontend/app/(app)/inventory/_lib/inventory-api.ts`, `frontend/app/(app)/inventory/receipts/_lib/stock-receipt-api.ts`, `frontend/app/(app)/invoices/[invoice_id]/page.tsx`, `frontend/app/(app)/invoices/page.tsx`, `frontend/app/(app)/layout.tsx`, `frontend/app/(app)/orders/_lib/order-api.ts`, `frontend/app/(app)/pos/_lib/pos-api.ts`, `frontend/app/(app)/products/_lib/product-api.ts`, `frontend/app/(app)/reports/_lib/report-api.ts`, `frontend/app/(app)/returns/_lib/return-api.ts`, `frontend/app/(app)/settings/_lib/settings-api.ts`, `frontend/app/(app)/settings/users/page.tsx`, `frontend/app/(app)/suppliers/_lib/supplier-api.ts`, `frontend/app/login/page.tsx`, `frontend/components/query-provider.tsx`, `frontend/components/session-cache.ts`, `frontend/components/ui/app-header.tsx`, `frontend/components/ui/app-sidebar.tsx`, `frontend/package.json`, `frontend/package-lock.json`, `frontend/vitest.config.ts`, `frontend/tests/login-performance.test.tsx`, `frontend/tests/session-cache.test.mjs`, `frontend/tests/session-layout.test.tsx`.

`tests/m1/link_test_profiles.py`, `tests/m1/m1_direct_record_access.py`, `tests/m1/m1_guarded_integration.py`, `tests/m1/m1_guarded_security_migrate.py`, `tests/m1/m1_live_auth_replay.py`, `tests/m1/m1_performance_probe.py`, `tests/m1/m1_security_grants.py`, `tests/m1/m1_security_state_checks.py`, `tests/m1/run_test_api.py`, `tests/m1/test_actor.py`, `tests/m1/test_auth_boundaries.py`, `tests/m1/test_auth_client_isolation.py`, `tests/m1/test_report_tenant_aggregates.py`, `tests/m1/test_stock_receipt_tenant_join.py`, `tests/m1/test_tenant_queries.py`.

`docs/plans/2026-12-01-m1-1-identity-tenant-scope-cache.md`, `docs/plans/2026-12-02-m1-1-performance.md`, this manifest, `AGENTS.md`, `PLANS.md`, `code_review.md` for the owner-directed performance acceptance rule.

## Explicitly excluded dirty paths

`app/services/ai/`, `evals/`, `test_llm.py`, `requirements.txt`, `docs/plans/2026-11-30-m0-engineering-foundation.md`, `docs/plans/2026-12-01-m1-2-rls-tenant-context.md`. The M1.2 draft stays separate. Reconcile any mixed M0/M1.1 dependency change in `requirements.txt` before staging; it is not silently included. Recheck `git status --short` and the exact diff immediately before any authorized staging.

## Review gates

- Fresh independent reviewer must inspect latest auth transport, revocation, actor join, dashboard aggregate, frontend transition and migration/grant diff against the approved plan; record findings and a rerun of one claimed PASS.
- Demonstrate fresh install and populated upgrade of `a61b2c3d4e5f` on the approved disposable PostgreSQL 17 CI service. Existing M0 runner ends at `8f1e2d3c4b5a` and does not satisfy this.
- Record applicable CI run/check status on the reviewed commit or PR. The TEN-03 red job remains expected and is not a M1.1 PASS.
- Owner alone accepts M1.1 COMPLETE and separately authorizes commit/push/merge. No original application DB access.
