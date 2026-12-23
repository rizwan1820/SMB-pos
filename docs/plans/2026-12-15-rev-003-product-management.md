# REV-003 - Product Management and Pricing

## Metadata
- Date: 2026-12-15
- Tier: FULL
- Revision: r3
- Status: REVIEW (implementation delivered; acceptance pending)
- Baseline: a39ce89
- Branch: codex/m1-2-rls-tenant-context
- Migration baseline: d7c8d9e0f1a2
- Owner approval: 2026-12-15, following Balansa comparison.
- Module: M02 - Products and Pricing

## 1. Objective and baseline
Extend existing product management without replacing
working SKU allocation, tenant isolation, pagination,
authorization or financial posting services.

Existing products require category and barcode.
Catalogue attributes and variants are not implemented.
Product creation currently owns its transaction.
Category mutations lack explicit product-style permissions.

## 2. Scope
A. Catalogue schema, attributes, variants and permissions.
B. Product APIs, validation and pricing.
C. Atomic opening stock and inventory integration.
D. Frontend implementation and integrated verification.

Preserve existing product IDs, SKUs, prices, stock
movements and transaction history.

## 2a. Requirements and references
- Master Product Requirements v2.3
- Document 04B Products and Pricing v1.1
- TS-02 Products and Pricing v1.0
- TS-03 Inventory and Stock Management v1.0
- Document 05 System Architecture
- Document 06 Implementation Roadmap
- Module 02 Balansa reference index
- Balansa Add Product screenshot, 2026-12-10

Balansa is a functional and UI reference, not an
authoritative internal architecture specification.

Exact feature-ID mapping and sensitive cross-module
requirements must be reconciled before affected edits.

## 3. Approved direction
- Product name only mandatory for catalogue creation.
- Category and barcode optional.
- Preserve automatic and manual SKU behaviour.
- Tenant-scoped brands, units, sizes and colours.
- Independently sellable variants.
- Lock variant and inventory tracking modes.
- Purchase, retail and wholesale prices.
- Separate purchase and sale tax/discount configurations.
- Compact General and Custom Fields interface.
- Existing green design system.
- Back, Save and Edit, Save actions.
- Atomic opening stock with idempotency protection.

Pending detailed decisions:
- Tax and discount calculation order and stacking.
- Accounting treatment of opening stock.
- Image storage configuration.
- Advanced unit conversions.
- Custom-field implementation.
- Exact catalogue permission mapping.

Do not implement unresolved sensitive behaviour.

## 4. Technical invariants
- TEN/AUTH: verified actor, tenant context, RLS,
  restricted grants and tenant-safe foreign keys.
- MON: exact Decimal values; server-authoritative money.
- INV/TXN: atomic posting, deterministic locks,
  duplicate prevention and rollback.
- AUD: preserve historical financial records.
- SEC/DEP: no secrets or unapproved dependencies.
- OFF/AI: no offline posting or AI dependency.
- FISC: no fiscal behaviour changes.
- DOC/WF/TST/REV: traceability, tests and independent review.

## 5. Environment
Guarded local PostgreSQL benchmark database only.
Synthetic fixtures and restricted runtime role.
No production access or dependency installation.

## 6. Migration and recovery
New migration after d7c8d9e0f1a2.
Never modify previously applied migrations.
Preflight existing data and constraints.
Verified backup before migration.
Test fresh installation and populated upgrade.
Preserve existing data and define forward recovery.

## 7. Acceptance criteria
AC-01 Name-only product creation.
AC-02 Automatic and manual SKU regression.
AC-03 Optional category and barcode.
AC-04 Tenant-scoped active barcode uniqueness.
AC-05 Catalogue attribute management.
AC-06 Independently sellable variants.
AC-07 Cross-tenant references rejected.
AC-08 Unauthorized mutations rejected.
AC-09 Exact purchase, retail and wholesale prices.
AC-10 Opening stock posted exactly once.
AC-11 Atomic rollback on opening stock failure.
AC-12 Existing history preserved.
AC-13 Search, filters and pagination.
AC-14 POS and inventory regression.
AC-15 Fresh and populated migration verification.
AC-16 Frontend, backend and independent review.

## 8. Implementation sequence
- [x] Batch A: Catalogue foundation.
- [x] Batch B: Product APIs and pricing.
- [x] Batch C: Inventory integration.
- [x] Batch D: Frontend and verification.

Add failing tests before testable behaviour changes.

## 9. Performance and verification
Five cold and thirty warm representative operations.
Record median, p95, SQL counts and DB checkouts.

Warm targets:
- Product list: median <2s, p95 <3s.
- Search: median <1s, p95 <2s.
- Product creation: median <2s, p95 <3s.
- Attribute creation: median <1s, p95 <2s.
- Opening stock: median <2s, p95 <3s.

Current verification evidence is recorded in the E2 reconciliation below.

## 10. Progress and handover
2026-12-15: Owner approved direction following
Balansa comparison.

Detailed migration constraints, exact file inventory,
feature traceability and unresolved sensitive policies
must be completed before their respective changes.

At initial approval, no application edits or migrations had occurred.


## B1 - Owner-approved catalogue permission mapping

Approved by owner on 2026-12-15.

- Authenticated tenant users may read catalogue resources.
- products.create authorizes creation.
- products.update authorizes rename and archive.
- Applies to categories, brands, units, sizes and colours.
- Route and service authorization are both enforced.
- No new permission grants or database roles are introduced.
- New catalogue names remain reserved after archival.
- Units are labels only; conversion rules remain gated.
- Existing category API contracts remain unchanged except
  for strengthened mutation authorization.
- Live tenant isolation and HTTP performance verification
  remain required before acceptance.

## Batch C - Owner-approved opening stock rules

Approved: 2026-12-15

- Opening stock is optional during product creation.
- Quantity must be positive with up to three decimal places.
- Unit cost must be explicitly supplied and nonnegative.
- Opening stock is permitted only before other stock movements.
- Only one opening balance per product in the current single-location model.
- Dedicated owner-managed permission: inventory.opening.post.
- Product creation, SKU allocation and opening posting are atomic.
- Identical request retries return the original successful result.
- Reusing a request key with changed payload returns HTTP 409.
- Preserve all historical inventory movements.
- Record opening quantity, unit cost and effective date.
- No fabricated purchases, supplier liabilities or payments.
- General-ledger integration and backdating remain deferred.
- Guarded local migration and verification only.
- Production deployment and final acceptance remain pending.


## REV-003 r3 ? Business timezone amendment

Owner approved: 2026-12-16.

C1.5 is inserted between C1 and C2.

- Add tenant-level IANA timezone configuration.
- Default: Asia/Karachi.
- Preserve historical timestamps and existing financial dates.
- Use timezone-aware UTC instants and explicit business-local dates.
- Expose timezone through authenticated business context.
- Introduce no additional authentication database queries.
- Preserve existing business-settings mutation restrictions.
- Opening stock uses the configured business-local date.
- Billing, reporting and other module integrations follow their revisions.
- Historical timezone assignment outside the synthetic local environment
  requires separate review.
- No new dependencies.
- Guarded local migration only after verified backup.
- Test invalid identifiers, midnight boundaries and DST transitions.
- No production deployment or final acceptance authorized.

## C2 implementation handover — 16 December 2026

Status: REVIEW, not COMPLETE. Authorized by the owner's explicit C2 request.
Database revision `0a1b2c3d4e5f` is owner-reported; no database connection or
migration was executed. C1/C1.5 and unrelated dirty work were preserved.
References: Document 05 sections 8/21, TS-02 WF-13, TS-03 shared posting and
INV-F08, bounded by the approved opening rules above.

### Implementation and transaction boundary

- Required positive three-decimal quantity, explicit nonnegative NUMERIC(12,2)
  cost and effective date; optional reference/notes. Nested input forbids extras.
  Name-only creation remains supported. StockRoute preserves nested decimal
  source literals. Standalone opening requires a UUID Idempotency-Key; product
  creation requires it only with opening_stock.
- One tenant session revalidates business, actor, role, epoch and
  inventory.opening.post; combined creation also requires products.create.
  The shared business guard precedes the durable posting claim. Existing
  catalogue validation and SKU allocation are reused in a no-commit helper.
- Opening helper locks the tenant product before checking any movement history,
  rejects inactive products, then reads authoritative Business.timezone and
  validates today using business_date. It flushes the cost/date movement.
- One outer commit covers product, SKU counter, movement and completed posting
  result; exceptions roll back everything. Neither extracted helper commits.
  Existing receiving, adjustment, checkout and financial policies are unchanged.
- Replay rechecks authorization, actor and fingerprint, then returns saved JSON
  before date/history checks or allocation. Combined result is
  `{product: <original snapshot>, opening_movement_id: <UUID>}`; durable decimal
  values are strings. Ordinary product response remains unchanged.
- History exposes nullable opening_unit_cost/effective_date without fabricating
  historical values. No frontend work was performed; stage D remains separate.

### C2 files (not a staging instruction)

- app/schemas/inventory.py, app/schemas/product.py, app/schemas/stock_quantity.py
- app/routes/inventory.py, app/routes/products.py
- app/services/inventory_service.py, app/services/product_service.py,
  app/services/posting.py
- tests/m1/test_opening_stock.py, tests/m1/test_stock_quantity.py
- This plan and the separate opening snapshot enforcement proposal below.

### Verification evidence

Schema regressions first: `.\.venv\Scripts\python.exe -m unittest tests.m1.test_opening_stock -q`
exited 1: four tests, two expected failures and two missing-field errors.
Intermediate focused guarded run: 17 passed in 0.649s, exit 0.
Final guarded backend discovery: **208 passed in 14.004s**, exit 0, including
**20 C2 tests** and existing checkout/product regressions. Opening quantity
fixtures gained explicit cost/date without weakening quantity assertions.

Exact guarded backend command (repository root):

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

Other commands, exit 0:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests/foundation -p test_m0_guard.py -v
.\.venv\Scripts\python.exe -m py_compile app/schemas/inventory.py app/schemas/product.py app/schemas/stock_quantity.py app/routes/products.py app/routes/inventory.py app/services/product_service.py app/services/inventory_service.py app/services/posting.py tests/m1/test_opening_stock.py tests/m1/test_stock_quantity.py
git diff --check
```

Foundation: **4 passed in 0.031s**. Syntax/whitespace: no errors.
Real offline SQLite SQL tests cover product/counter/movement/claim rollback
after movement flush, successful commit, original snapshot replay, payload
conflict, actor isolation, stale epoch/role/business and denied permissions.
Mock-based tests isolate date boundaries and ordering. SQLite does not establish
PostgreSQL RLS, numeric fidelity, row locking or migration correctness.

### Remaining gates and historical runner compatibility

- PostgreSQL NOT RUN: restricted runtime RLS; concurrent same/different keys;
  opening versus checkout/receipt/adjustment; revocation/epoch changes during
  posting; SKU contention; pre-commit failure and disconnect recovery; retries
  across midnight. Verify all four records roll back and no duplicate movement
  or SKU, using actual runtime roles and tenant/actor isolation.
- Performance NOT MEASURED on PostgreSQL: cold/warm p50/p95, SQL and checkouts
  for standalone/combined/replay including contention. One posting session and
  no post-commit refresh are visible in code, not measured latency evidence.
  Passing existing offline catalog budgets do not benchmark opening operations.
- `tests/m1/m1_2_guarded_posting.py` is NOT RUN and incompatible as-is: its opening
  call needs explicit cost, business-timezone-derived date, UUID key and
  inventory.opening.post grant. Use an epoch-bearing actor and current schema;
  do not use date.today() for opening. Its broader receipt/return fixtures need
  their own current-contract preflight. Do not substitute this historical
  environment runner for guarded local PostgreSQL acceptance.
- Existing database checks permit legacy null/null snapshots, and thus new
  direct SQL inserts with missing snapshots. API validation is enforced;
  [separate insert-only enforcement proposal](2026-12-16-rev-003-opening-snapshot-enforcement-proposal.md)
  awaits approval. No migration was prepared or applied.
- Independent review and owner acceptance pending. Implementation-session
  self-review is not independent review. No production-readiness claim.


## E2 - Implementation reconciliation

Date: 2026-12-16
Status: REVIEW - not COMPLETE.

This section supersedes outdated execution statuses in earlier
handover sections while preserving their historical evidence.

### Implementation delivered

- Name-only product creation.
- Optional category and barcode.
- Existing automatic and manual SKU allocation.
- Tenant-scoped catalogue attributes and permission enforcement.
- Purchase, retail and wholesale price fields.
- Atomic product creation with optional opening stock.
- Opening quantity, cost and effective-date snapshots.
- Business-local date calculation using tenant timezone.
- Dedicated product creation page and catalogue management.
- Progressive catalogue loading and bounded attribute lookup.
- Save and Edit workflow and duplicate-submission protection.
- Opening cost defaults to purchase price, preserving manual
  overrides and explicit zero.
- Existing green design system.

### Migration evidence

Guarded local PostgreSQL migrations applied:

- e8d9e0f1a2b3: catalogue foundation.
- f9e0f1a2b3c4: opening stock foundation.
- 0a1b2c3d4e5f: business timezone.
- 1b2c3d4e5f60: new opening snapshot enforcement.

Populated upgrade checks and pre-migration backups completed.
Historical data preservation checked during migration.
Backup restoration rehearsal remains pending.

### E1 final regression evidence

- Backend: 223 tests passed in 11.675 seconds.
- Foundation: 4 tests passed in 0.017 seconds.
- Frontend: 170 tests passed across 18 files in 13.53 seconds.
- Total: 397 automated tests passed.
- TypeScript: passed.
- ESLint: zero errors, ten warnings.
- Production build: passed, 23/23 pages generated.
- Alembic: single head, 1b2c3d4e5f60.
- Git diff validation: passed.

### PostgreSQL opening stock acceptance

Owner-reported C3 acceptance: 17 scenarios passed.

Evidence:
tests/foundation/.m0-backups/rev003-c3-acceptance-20261216-103220.json

Service-level tests covered concurrency, rollback, replay,
authorization, SKU contention and opening stock integrity.

Service-level performance evidence is not equivalent to
complete HTTP or browser performance acceptance.

### Outstanding acceptance and limitations

- Independently sellable variants remain unimplemented.
- Advanced unit conversions remain deferred.
- Separate purchase and sale tax/discount policies remain gated.
- Custom fields and image storage remain gated.
- Opening stock general-ledger treatment remains deferred.
- Ordinary product creation lacks durable idempotency.
- In-memory submission recovery does not survive full reload.
- Complete HTTP and browser performance sampling remains pending.
- Earlier browser authentication error requires reconciliation.
- Fresh installation and backup restoration rehearsal remain pending.
- Historical runner compatibility requires final verification.
- Final cross-module regression and requirements traceability pending.
- Independent review and owner acceptance remain pending.

### Release control

No production deployment or final release acceptance authorized.
Do not include unrelated AI dependencies or temporary source exports.
Review timezone dependency packaging before staging requirements.txt.

E1: PASSED.
E2: PASSED. Existing tzdata pin verified; unrelated dependency changes excluded.
E3: Outstanding acceptance checks pending.
E4: Independent review pending.
E5: Owner approval and controlled commit pending.


### E2 dependency reconciliation

- Existing baseline includes tzdata==2026.3.
- REV-003 requires no additional dependency changes.
- Seven unrelated dependency additions remain local.
- requirements.txt must be excluded from the REV-003 commit.
- Temporary source-review exports must remain untracked.


## E3.3 - Owner-approved CI verification amendment

Approved: 2026-12-16.

- Extend verification to the existing disposable GitHub Actions
  PostgreSQL 17 service.
- Preserve existing local and CI database guards.
- Verify fresh installation through revision 1b2c3d4e5f60.
- Preserve all historical CI verification jobs.
- No production database access or deployment.
- E3.2 local backup restoration succeeded; expected record counts,
  revision, RLS flags and validated constraints were confirmed.
- Exact restored row reconciliation remains outstanding.
- E3.3 CI execution remains pending.
- Independent review and controlled commit require separate approval.
