# REV-002 - Automatic SKU Generation

## Metadata
- Date: 2026-12-15
- Owner: Rizwan
- Branch: codex/m1-2-rls-tenant-context
- Baseline: c234638
- Revision: r2
- Tier: FULL
- Status: IN_PROGRESS
- Approval: Owner explicitly approved r1 and r2 on 2026-12-15.

## 1. Objective and baseline

Allow product creation without a manually entered SKU.
Preserve existing product identities and SKU values.

Local read-only audit:
- Products: 3002
- Exact duplicate groups: 0
- Normalized duplicate groups: 0
- Blank SKUs: 0
- Surrounding spaces: 0
- Automatic-format SKUs: 0

Current migration head: a493a4b5c6d7.
No existing tenant SKU uniqueness index.
Unrelated requirements.txt changes remain excluded.

## 2. Scope and expected files

- app/models/product.py
- app/models/product_sku_counter.py (new)
- app/schemas/product.py (confirm actual path)
- app/services/product_service.py
- app/services/product_sku.py (new)
- Model registration where required
- One new Alembic migration
- frontend/app/(app)/products/_components/product-form-dialog.tsx
- frontend/app/(app)/products/_lib/product-api.ts
- Focused backend, PostgreSQL and frontend tests

Confirm exact paths before implementation.

Excluded: barcode changes, variants, pricing, inventory,
financial posting, dependency changes and production migration.

## 3. Requirements and traceability

Module: M02 Products and Pricing.
Master: MPR-05 and PH1-05.03.
Functional: Document 04B v1.1/doc-r1, SKU uniqueness
and section 04B.9 automatic generation proposal.
Technical: TS-02 v1.0/doc-r1, tenant SKU constraints.
Reference: docs/references/module-02/README.md.
These specifications remain review drafts.
This task requires specific owner authorization.

Reuse existing product form, green design system,
tenant sessions and invoice-counter architectural pattern.
Do not modify financial invoice numbering.

## 4. Proposed decisions and implementation

- Generate SKU-000001, SKU-000002 and onward.
- Independent counter per business.
- Preserve manual SKUs and leading zeros.
- Case-insensitive uniqueness using lower(btrim(sku)).
- Trim new manual SKU inputs; maximum 100 characters.
- Missing, null or whitespace-only creation SKU generates.
- Explicit blank or null update SKU is rejected.
- Omitted update SKU preserves existing value.
- Archived products retain their current SKU reservation.
- Existing SKUs are not rewritten.

Create a dedicated product_sku_counters table with
business_id primary key and BIGINT last_value.
Use atomic PostgreSQL upsert with RETURNING.
Enforce positive counter values and increment-only updates.

Enable and force RLS in the same migration.
Require verified actor and matching tenant context.
Restrict runtime grants; deny public access and deletion.

Enforce normalized tenant SKU uniqueness with a database
unique expression index covering all product statuses.

Use targeted conflict handling and bounded retries for
automatic SKU collisions, including concurrent manual writes.
Do not swallow unrelated integrity errors.
Counter allocation and product creation share one transaction.
Failed creation rolls back both operations.

Preserve existing route permissions and category ownership
validation. No frontend-generated authoritative identifiers.

## 5. UI behavior

Reuse existing product dialog.
Creation label: SKU (optional).
Placeholder: Leave blank to generate automatically.
Editing retains required SKU validation.
Display understandable duplicate SKU errors.
Preserve loading, disabled submission and cache invalidation.
No separate SKU-generation API request.

## 6. Migration and recovery

Alembic additive migration after a493a4b5c6d7.
Pause local writers and take a verified backup before upgrade.
Lock products before duplicate and blank preflight checks.
Fail closed if historical data cannot be fully inspected.
Abort on normalized duplicates; never rename existing SKUs.
Validate fresh and populated upgrade paths.
Verify runtime grants, RLS and index enforcement.
Recovery through reviewed rollback or forward correction.
No production execution authorized.

## 7. Acceptance criteria

AC-01: Missing, null, empty and whitespace creation SKU generates.
AC-02: Manual SKU and leading zeros preserved.
AC-03: Normalized duplicate rejected within a business.
AC-04: Same SKU allowed across businesses.
AC-05: Ten concurrent automatic creations remain unique.
AC-06: Concurrent manual/automatic collisions handled safely.
AC-07: Failed creation rolls back counter and product.
AC-08: Missing context and foreign tenant counter access denied.
AC-09: Existing SKUs and product IDs remain unchanged.
AC-10: Archived SKU cannot be assigned to another product.
AC-11: Omitted update preserves SKU; blank update rejected.
AC-12: Unauthorized creation and foreign category denied.
AC-13: Existing pagination, search and barcode behavior preserved.
AC-14: Frontend creation works with blank or manual SKU.
AC-15: Migration fails safely on duplicate historical data.

## 8. Performance

Measure baseline and revised manual/automatic creation.
Five independent cold samples and 30 warm samples per case.
Record p50/p95, SQL statements and database checkouts.
Target one frontend submission request and one service
transaction, with bounded collision handling.
Target warm usable creation median below 2 seconds,
p95 below 3 seconds in the local benchmark environment.
Measure ten concurrent creations and counter contention.
Do not weaken security or integrity to meet timing targets.

## 9. Implementation sequence

1. Confirm exact files, permissions and model registration.
2. Obtain explicit approval of this plan revision.
3. Add focused regression tests.
4. Implement model, migration and counter service.
5. Implement backend creation and update validation.
6. Implement frontend changes.
7. Backup and migrate verified disposable local PostgreSQL.
8. Verify concurrency, isolation, rollback and performance.
9. Run backend/frontend regression, lint, types and build.
10. Browser acceptance and independent review.
11. Record evidence and obtain commit/push authorization.

## 10. Engineering controls

TEN-01 through TEN-07, AUTH-01, SEC-01 through SEC-04,
AUD-02, DB-01, DOC-04 through DOC-08, DEP-01,
WF-01 through WF-05, TST-01 through TST-05,
REV-01 through REV-03.

Financial posting, money calculations and stock mutations
are unchanged. No new dependencies or external services.

## 11. Verification and handover

Local read-only SKU audit: PASS (owner terminal evidence).
REV-004 baseline: 199 automated tests passed.
REV-002 regression: NOT RUN.
Migration verification: NOT RUN.
Concurrency and RLS: NOT RUN.
Performance: NOT RUN.
Browser acceptance: NOT RUN.
Independent review: NOT RUN.
Final owner acceptance: Pending.

No deployment or merge authorized.

## 12. Owner-approved authorization extension

Approved: 2026-12-15.

- Introduce products.create and products.update permissions.
- Grant both permissions to existing and future business owners.
- Allow authorized delegation through existing role management.
- Enforce named permissions before product mutations.
- Deny unauthorized requests with HTTP 403.
- Preserve tenant isolation and existing administrative protections.
- Test owner access, employee grants and unauthorized requests.
- Do not automatically grant permissions to non-owner roles.
- Broader module authorization remains outside REV-002.



## 13. Owner-approved collision handling

Approved: 2026-12-15, revision r2.

This section supersedes the increment-only restriction in section 4.

- Permit controlled forward counter advancement.
- Never decrease a counter or change its business identity.
- Preserve existing and manually entered SKUs.
- Preserve normalized tenant SKU uniqueness.
- Handle more than 100 consecutive occupied automatic-format SKUs.
- Preserve atomic product creation and counter rollback.
- Preserve forced RLS and restricted runtime privileges.
- Avoid full product scans during normal allocation.
- Add a new migration after b5a6b7c8d9e0.
- Do not modify the previously applied migration.
- Verify concurrent allocation, collision recovery and rollback.
- No production migration authorized.

## 14. Continuation authorized by owner ? 15 December 2026

Owner explicitly requested first-available sequential recovery above the
current counter, permission-aware Add/Edit, authorization review and focused
integration/regression evidence. This replaces high-watermark recovery in r2.
Applied b5a6b7c8d9e0 and c6b7c8d9e0f1 remain immutable.

Historical owner-executed evidence, preceding this correction: local revision
c6b7c8d9e0f1; backend 134, foundation 4, frontend 80 passed; TypeScript/build
passed; browser automatic/manual/duplicate/edit/search and employee create
403 passed; ten concurrent counter allocations averaged 38.15 ms; automatic
product creation returned SKU-000021 and SKU-000022. These are not results
for the current correction or concurrent complete product creation.

Implementation: indexed recursive probes find the first missing normalized
SKU above the already locked counter. Normal allocation remains one upsert
without product scans. The 100-attempt bound applies only to repeated races
with concurrent manual inserts; a single recovery can traverse more than
100 occupied values. Counter/product rollback and targeted unique-conflict
handling remain unchanged. No distant suffix is cast or used as a maximum.

Frontend: reuse verified workspace identity, sessionFetch, scoped React Query
and role_grants. Opt-in include_permissions on the existing products page
request adds one permission SELECT in the same verified transaction, no extra
HTTP request. Hide Add/Edit and dialog while permissions are loading,
malformed, denied or unavailable. Backend mutation enforcement is retained.

Expected additions: d7c8d9e0f1a2 migration proposal (NOT APPLIED), product
page/table permission tests, guarded local PostgreSQL SKU runner. Existing
schema, product identity and financial calculations are unchanged.

### Consolidated approval/verification boundaries
- Proposed d7c8d9e0f1a2 constrains forward jumps to the first free canonical
  value; +1 stays fast. RLS, tenant immutability and deletion restrictions
  remain. Owner approval required before applying this new migration.
- b5a6b7c8d9e0 seeds MAX(canonical numeric SKU), including distant manual
  values and BIGINT maximum. A later migration cannot safely distinguish an
  unused seed from a legitimately allocated counter. Resetting such counters
  would violate the approved no-decrease rule. No silent reseed implemented.
  Recommend explicit approval for a migration-time reconciliation of proven
  seed-only counters, with writer pause and evidence; until resolved, fresh
  upgrades containing distant numeric SKUs remain blocked for release.
- Archive and supplier assignment are tenant-scoped but lack named mutation
  permission checks. Mapping archive to products.update or introducing
  products.archive, and selecting supplier-assignment permission, require
  owner scope approval. No extension implemented.
- create_business is disabled with HTTP 403; normal role creation creates
  non-Owner roles. Existing Owner grants are backfilled by b5a6b7c8d9e0 and
  protected by ADMIN_PERMISSIONS, but no enabled future-business Owner
  provisioning workflow was found. Do not claim future provisioning verified.
- Guarded runtime/migrator credentials are absent from this agent environment.
  Live PostgreSQL tests and latency measurements must remain pending until
  the owner runs the guarded runner; never obtain credentials from app files.

## 15. Current verification and handover — 15 December 2026

Self-review only, not independent review. No live database access, migration
application, staging, commit, push or deployment in this continuation.

### Executed evidence

All final checks below exited 0. Frontend commands run from frontend/.

| Check | Exact command | Current result |
|---|---|---|
| Backend | Guarded discovery block below | 136 passed, 11.284s |
| Foundation | `.\.venv\Scripts\python.exe -m unittest discover -s tests/foundation -p test_m0_guard.py -v` | 4 passed, 0.041s |
| Frontend | `node node_modules/vitest/vitest.mjs run` | 84 passed, 14 files, 12.48s |
| Session cache | `node --experimental-strip-types --test tests/session-cache.test.mjs` | 5 passed |
| TypeScript | `node node_modules/typescript/bin/tsc --noEmit --incremental false` | No diagnostics |
| Full lint | `node node_modules/eslint/bin/eslint.js .` | 0 errors, 11 existing warnings |
| Build | `npm.cmd run build` | Successful, 22/22 pages |
| Whitespace | `git diff --check` | No output |
| Migration graph | `.\.venv\Scripts\python.exe -m alembic heads` | d7c8d9e0f1a2 (head); graph only, not applied revision |
| Python syntax | `.\.venv\Scripts\python.exe -m py_compile app/services/product_sku.py tests/m1/run_local_sku_regression.py migrations/versions/d7c8d9e0f1a2_product_sku_first_gap_guard.py` | Passed; not PostgreSQL function validation |

Vitest ran with sandbox escalation for esbuild access. Existing JSDOM navigation
notices and the standalone Node module-type warning remain. No dependencies
installed. PostgreSQL and browser results for this correction remain NOT RUN.

### Performance

- Product-list permissions use the same request and verified transaction:
  HTTP SQLite test confirms 2 checkouts/7 SQL versus existing pagination 2/6.
  Legacy/picker callers retain their budgets because permissions are opt-in.
- Product creation detaches the flushed INSERT RETURNING row before commit,
  eliminating the post-commit refresh. Actual SQLite service regression verifies
  complete ID/defaults/timestamps with 1 checkout and 6 SQL statements.
- Expected PostgreSQL service budget: one checkout, manual 7 statements,
  automatic 8, including tenant binding and savepoint statements. These are
  targets, not measured PostgreSQL results. Collision work is proportional to
  the contiguous occupied run; no global product scan on normal allocation.
- Live cold/warm p50/p95, full-creation contention and trigger behavior remain
  pending. Earlier 38.15ms counter-only evidence does not establish these.

### Changed in this continuation

- app/services/product_sku.py; app/services/product_service.py;
  app/routes/products.py.
- frontend/app/(app)/products/page.tsx;
  frontend/app/(app)/products/_components/product-table.tsx;
  frontend/app/(app)/products/_lib/product-api.ts.
- tests/m1/test_product_sku.py; tests/m1/test_tenant_queries.py; this plan.
- New: migrations/versions/d7c8d9e0f1a2_product_sku_first_gap_guard.py;
  tests/m1/run_local_sku_regression.py;
  frontend/tests/product-permissions.test.tsx.

Other pending REV-002 work was preserved. Applied b5/c6 migration files were
not edited. requirements.txt and AI experiments remain excluded.

### Repeatable offline backend command (repository root, PowerShell)

```powershell
@'
import os, unittest
from unittest.mock import patch
os.environ.update(DATABASE_URL='postgresql+psycopg://offline:offline@127.0.0.1:1/offline', SUPABASE_URL='https://synthetic.invalid', SUPABASE_KEY='synthetic-test-only', SUPABASE_ADMIN_KEY='', LOCAL_BENCHMARK_MODE='0', M0_TEST_MODE='0', M0_RUNNER_TEST_MODE='0', FRONTEND_URL='http://localhost:3000')
import dotenv, psycopg, socket
with patch.object(dotenv,'load_dotenv',return_value=False), patch.object(psycopg,'connect',side_effect=AssertionError('Live DB prohibited')), patch.object(socket,'create_connection',side_effect=AssertionError('Network prohibited')):
    result=unittest.TextTestRunner(verbosity=1).run(unittest.TestLoader().discover('tests/m1',pattern='test_*.py'))
    raise SystemExit(not result.wasSuccessful())
'@ | & .\.venv\Scripts\python.exe -
```

### Owner commands — NOT executed

After explicit d7 migration approval, pause benchmark writers and verify the
backup required by section 6. The migration command prompts for the password
and validates the pinned local target; it never uses the application .env.

```powershell
@'
import os
from getpass import getpass
from sqlalchemy.engine import URL
from alembic import command
from alembic.config import Config
from app.database.local_benchmark_guard import MIGRATOR, verify_local_connection
for key in ('M0_TEST_MODE', 'M0_RUNNER_TEST_MODE', 'DATABASE_URL'):
    os.environ.pop(key, None)
os.environ['LOCAL_BENCHMARK_MODE'] = '1'
url = URL.create('postgresql+psycopg', username=MIGRATOR, password=getpass('Local migrator password: '), host='127.0.0.1', port=55433, database='smb_pos_local_benchmark')
raw = url.render_as_string(hide_password=False)
verify_local_connection(raw, MIGRATOR)
os.environ['LOCAL_BENCHMARK_MIGRATOR_URL'] = raw
command.upgrade(Config('alembic.ini'), 'd7c8d9e0f1a2')
'@ | & .\.venv\Scripts\python.exe -

.\.venv\Scripts\python.exe -m tests.m1.run_local_sku_regression
```

The integration runner prompts for the guarded runtime password and requires
the new trigger, forced RLS and normalized uniqueness index. It uses existing
synthetic A/B profiles, creates and retains synthetic products, never deletes
rows or rewinds counters. Keep other benchmark writers paused. Prepared cases:
manual/automatic creation, 150 contiguous collisions, distant BIGINT SKU, ten
concurrent full creations, manual/automatic race, duplicate/archive reservation,
rollback, foreign tenant/category and unauthorized mutation denial, missing
context and illegal counter jumps. It measures five cold and 30 warm creations
per mode and SQL/checkout counts. Prepared does not mean passed. Fresh-upgrade
seeding remains blocked by the separate reconciliation decision.

Browser checks pending: create-only/update-only/neither grant; slow/failed
permissions; permission revocation and re-login; preservation of entered SKU
after rejection. Independent review and human evidence spot-check remain pending.

### Consolidated decisions/readiness

1. Approve applying d7c8d9e0f1a2, then execute guarded PostgreSQL checks.
2. Approve a specific reconciliation for proven seed-only counters or leave
   affected fresh upgrades blocked. Never indiscriminately reset counters or
   edit applied history; the no-decrease exception needs explicit approval.
3. Decide archive/supplier-assignment permission mapping. Recommendation:
   products.update for these catalog mutations, followed by denial tests;
   this broader scope has not been implemented.
4. Future-business Owner provisioning has no enabled workflow. Keep it blocked
   until separately specified, including both product grants when implemented.

Ready for development review with limitations; merge/release and owner COMPLETE
are not endorsed while migration, live guarantees and seed/authorization risks
remain unresolved.

## 16. Owner-approved closure batch ? 15 December 2026

Owner approved: apply d7c8d9e0f1a2 ONLY to guarded local benchmark after review,
preflight and verified backup; preserve every existing counter; audit historical
seeds, with separate approval for any reset; prevent the same exhaustion on
fresh installations. Archive and supplier assignment require products.update
at route AND service boundaries, including existing active actor/session epoch
checks. Future onboarding MUST provision products.create and products.update
atomically with the business Owner role; no onboarding module is authorized here.

Fresh-install protection: immutable b5 migration can seed an unsafe maximum
when upgrading a pre-SKU populated database. Add a read-only Alembic preflight
before migrations when the counter table does not yet exist: allow empty
installs and contiguous canonical SKU prefixes, reject sparse/high-watermark
seeds. No existing counter is changed. Apply migrations before importing new
catalog data. Existing counters are audited, not reset; ambiguity between
manual and automatic historical SKUs is reported, not guessed.

Expected additional files: app/database/sku_migration_guard.py, migrations/env.py,
focused guard/authorization tests, read-only guarded local SKU audit runner.
Migration d7 itself has no data rewrite or counter reset. Live operations are
still conditional on available guarded credentials and verified backup evidence.


## 17. Development checkpoint verification

Date: 2026-12-15

Status: Development checkpoint ready; final acceptance pending.

### Automated verification

- Backend: 142/142 passed.
- Foundation: 4/4 passed.
- Frontend: 85/85 passed across 14 files.
- Session cache: 5/5 passed.
- TypeScript: passed.
- ESLint: zero errors, 12 warnings.
- Production build: 22/22 pages.
- Git whitespace validation: passed.

### Local PostgreSQL verification

- Guarded local benchmark database only.
- Pre-migration backup archive and SHA256 verified.
- Backup restoration has not been tested.
- Migration d7c8d9e0f1a2 applied successfully.
- Existing product count of 3005 preserved during migration.
- Existing SKU counter of 22 preserved during migration.
- Product RLS and forced counter RLS preserved.
- Historical audit found gaps but no exhausted counter.
- No counter reset or existing SKU rewrite performed.
- Synthetic Tenant B category prepared.
- Actual automatic and manual product creation passed.
- Recovery across 150 occupied SKU values passed.
- Distant BIGINT-boundary manual SKU handling passed.
- Ten concurrent product creations passed.
- Concurrent manual/automatic collision recovery passed.
- Duplicate and archived SKU reservation passed.
- Transaction rollback and tenant isolation passed.
- Unauthorized and stale actor rejection passed.
- Synthetic regression products and supplier retained.

### Service-level performance

Five cold and thirty warm samples per creation mode.

| Metric | Manual | Automatic |
|---|---:|---:|
| Cold median | 129.25 ms | 123.83 ms |
| Warm p50 | 12.23 ms | 14.46 ms |
| Warm p95 | 14.88 ms | 17.35 ms |
| SQL statements per operation | 8 | 9 |
| Connection checkouts | 1 | 1 |

Measurements use the guarded local service test runner.
They are not end-to-end HTTP or browser measurements.

### Outstanding acceptance items

- Final browser permission and UI verification.
- Independent code and migration review.
- Initial SKU migration guard scope review.
- Permanent historical audit runner correction.
- Fresh-install and populated-upgrade acceptance.
- End-to-end HTTP and browser latency measurements.
- Future owner provisioning permission guarantees.
- Final owner acceptance.

No production migration, deployment or merge authorized.
Unrelated requirements.txt changes excluded from checkpoint.
