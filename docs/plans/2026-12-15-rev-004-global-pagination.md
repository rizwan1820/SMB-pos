# REV-004 - Global Server-Side Pagination

## Metadata
- Date: 2026-12-15
- Revision: r1
- Status: IN_PROGRESS (invoice decision approved; r1 retained)
- Branch: codex/m1-2-rls-tenant-context
- Baseline: 1df344f
- Tier: FULL
- Owner approval: 2026-12-15, explicit approval of proposed approach.

## 1. Objective
Standardize server-side pagination across existing applicable POS/ERP
management tables without breaking existing consumers or weakening
tenant isolation, security or performance.

## 2. Existing baseline
- Products and customers already use bounded limit/offset queries.
- Existing catalog HTTP budget: two checkouts and five SQL statements.
- Frontend pagination is inconsistent and commonly fixed at 25 rows.
- Existing POS and selector consumers expect array responses.
- Existing unrelated requirements.txt changes remain excluded.

## 3. Approved decisions
- Retain offset pagination for current management tables as a controlled
  exception to Document 05 stable cursor guidance.
- Reconsider cursor pagination for high-volume histories based on evidence.
- Default page size 25; supported UI sizes 10, 25, 50 and 100.
- Preserve existing array responses by default.
- Opt-in include_total=true returns items, total, limit and offset.
- Use allowlisted server-side sorting and deterministic ID tie-breakers.
- Preserve exact barcode priority in existing scanner workflows.
- Reuse existing React Query, tenant context and shared UI components.
- No new dependencies or database migrations currently authorized.

## 4. Implementation batches
1. Shared backend contract and frontend pagination foundation.
2. Products and customers.
3. Suppliers, categories and users.
4. Inventory, stock movements and stock receipts.
5. Orders, invoices and returns.
6. Applicable reports, POS and shared selectors.
7. Integrated verification and independent review.

Inspect exact files, dependencies and applicable specifications before
each batch. Record affected feature IDs and expected files before edits.
Stop for approval if scope, permissions, schema or business rules change.

## 5. Requirements and traceability
- Document 05: approved architecture baseline, pagination and shared UI.
- Document 06: accepted implementation planning baseline.
- Master v2.3: draft requirements, shared table and pagination guidance.
- TS-01: bounded lists and allowlisted search/filter/sort.
- TS-02: product catalog pagination and cost visibility.
- TS-03: inventory pagination and deterministic ordering.
- TS-04 through TS-09: applicable transaction and reporting list contracts.
- REV-004: owner-approved shared pagination behavior.

Technical and functional drafts do not authorize additional business
features. Exact module feature mappings will be recorded per batch.

## 6. Engineering invariants
- TEN-01 through TEN-07: verified tenant context, RLS and isolated caches.
- AUTH-01 through AUTH-03: preserve existing authorization boundaries.
- SEC-01/02: bounded inputs, allowlisted sorting and parameterized queries.
- MON/INV/TXN: no financial, inventory or posting behavior changes.
- DEP-01/02: no dependency changes.
- DB-01: no schema changes without separate approval.
- WF/TST/REV/DOC: scoped implementation, evidence and independent review.

## 7. Acceptance criteria
- AC-01: Correct filtered totals and tenant-scoped rows.
- AC-02: Maximum 100 records per request.
- AC-03: First, Previous, Next and Last navigation below tables.
- AC-04: Correct record ranges, page counts and empty states.
- AC-05: Search/filter/sort/page-size changes reset to first page.
- AC-06: Stable ordering for duplicate sort values.
- AC-07: Recover from out-of-range pages after mutations.
- AC-08: Preserve legacy API consumers and barcode priority.
- AC-09: Reject invalid pagination and sorting inputs.
- AC-10: Preserve tenant isolation during session changes.
- AC-11: Loading, error, responsive and keyboard-accessible states.
- AC-12: No regression in financial or inventory behavior.

## 8. Performance acceptance
- One collection API request per page change.
- Catalog requests: maximum two database checkouts.
- Legacy catalog requests: maximum five SQL statements.
- Count-enabled catalog requests: maximum six SQL statements.
- Warm first-visible catalog data: median below 2s, p95 below 3s.
- Measure cold first-use and warm p50/p95.
- Test first, middle and last pages against synthetic scale fixtures.
- Inspect query plans before proposing new indexes.
- No N+1 queries or full dataset loading for management tables.

Separate count and page statements may observe concurrent changes.
Do not claim snapshot consistency; handle stale page boundaries safely.

## 9. Environment and recovery
- Existing isolated local PostgreSQL and synthetic fixtures.
- Existing SQLite regression tests for application behavior.
- PostgreSQL runtime verification required for actual RLS guarantees.
- Preserve existing migration head and database contents.
- Code rollback through Git if required.
- No cloud migration, deployment or merge authorized.

## 10. Verification
- Baseline regression tests: NOT RUN for this revision.
- Pagination contract tests: NOT RUN.
- Tenant isolation tests: NOT RUN.
- Query budget and performance tests: NOT RUN.
- Frontend regression, lint, types and build: NOT RUN.
- Browser acceptance: NOT RUN.
- Independent review and CI: NOT RUN.

## 11. Progress
2026-12-15: Initial source inspection completed.
2026-12-15: Owner approved r1 approach and implementation sequence.
Next: Shared pagination foundation and catalog regression tests.

### Continuation inspection — 15 December 2026

- Owner reports batches 1–3 implemented: shared pagination, Products,
  Customers, Suppliers, Categories and Users. Worktree inspection confirms
  those pending files. The earlier “Next” entry above is historical.
- Owner-executed historical evidence preceding this continuation: backend
  106/106, frontend 71/71, TypeScript passed, production build 22/22 pages.
  These suites were not rerun during this inspection; Batch 2 browser
  acceptance remains pending. No independent-review claim is made.
- Remaining batches 4–6 are not completed. Existing implementation and
  unrelated requirements.txt changes are preserved.

#### Blocking decision: invoice row identity and multiple payments

Scope/traceability: batch 5, AC-01/06/08/12, TS-07 M07-F01 invoice search,
Document 05 shared financial authority, AGENTS.md DOC-02/04, MON-02/05,
WF-03 and section 12. No new payment business policy is authorized by REV-004.

`app/services/invoice_service.py:get_invoices` joins Payment by order and
tenant, projects a single payment_method/payment_status pair, and applies
limit/offset to the joined rows. `app/models/payment.py` and the checked
migration definitions do not enforce one payment per order. Consequently,
one invoice can occupy multiple rows/pages. A naive count would count payment
rows; DISTINCT cannot merge differing method/status values. Selecting an
arbitrary first/latest payment would silently discard financial information.

Focused reproduction executed on 15 December, exit 0: an inline Python
harness piped to `.\.venv\Scripts\python.exe -` created only an in-memory
SQLite database with the existing Customer/Order/Invoice/Payment models,
one synthetic invoice and two synthetic payments (cash/bank_transfer).
It called the actual get_invoices service at limit=1, offsets 0 and 1,
patching tenant_session to the in-memory session and blocking psycopg.connect
and socket.create_connection. Assertions confirmed identical invoice IDs
on successive pages with different payment methods. Output:
`CONFIRMED: one invoice appears on two successive pages with different payment methods.`
This establishes a query/cardinality defect, not PostgreSQL RLS evidence or
proof that existing application data contains such records. No application
database, migrations, posting paths or credentials were accessed.

Owner decision required before completing invoice pagination: approve one
row per invoice in the opt-in paginated response with all associated payment
method/status pairs retained in a bounded-to-page batched read and displayed
without inventing an aggregate settlement status (recommended), or specify
another authoritative display rule. Preserve the legacy response contract.
The recommendation changes the opt-in invoice display contract and is not
implemented pending approval. No schema/index change is proposed.

Continuation changed this plan only. Broader regressions/build/lint, remaining
module implementation, measured query budgets, live timing/RLS/browser
acceptance and independent review remain outstanding. REV-004 is not ready
for acceptance, merge or production release. This was a targeted self-review.

### Approved invoice decision ? 15 December 2026
Owner explicitly approved unique invoices for include_total=true, counting
invoices independently of payments, with all payment method/status pairs
preserved. Zero/one/multiple payments supported; no aggregate settlement
status or monetary changes. Legacy array response remains unchanged. Fetch
payments in one tenant-scoped batch for the returned page, in the same service
session. Payment filters, if used, must use EXISTS rather than multiplying
invoice rows. Expected files: invoice route/service, invoice page, shared
pagination utilities, focused invoice pagination tests. AC-01/06/08/12 and
TS-07 M07-F01; budget: count + page + optional payments, one service checkout.
Remaining batches retain the existing plan scope and authorization.

## Development checkpoint - 2026-12-15

Status: Implementation checkpoint; final acceptance pending.

### Automated verification

- Foundation: 4/4 passed.
- Backend regression: 115/115 passed.
- Frontend regression: 80/80 passed across 13 test files.
- TypeScript: passed.
- ESLint: zero errors, 11 warnings.
- Production build: 22/22 pages generated.
- Git diff check: clean.

### Local PostgreSQL verification

Read-only guarded runtime connection verified against PostgreSQL 17.

- Tenant A: 1502 products and 1001 customers.
- Tenant B: 1500 products and 1000 customers.
- First, middle and last pages verified.
- Page sizes 10, 25, 50 and 100 verified.
- Tenant-specific counts and row isolation passed.
- Missing-context access prevention passed.
- Pooled connection reuse passed.
- No connection leaks detected.

### Database/service performance

Five fresh-connection samples and 30 warm samples per case.

| Collection | Include total | Cold p50 ms | Warm p50 ms | Warm p95 ms | Checkouts | SQL |
|---|---|---:|---:|---:|---:|---:|
| Products | No | 108.50 | 15.81 | 20.93 | 1 | 4 |
| Products | Yes | 131.59 | 21.44 | 24.55 | 1 | 5 |
| Customers | No | 106.83 | 12.98 | 16.17 | 1 | 4 |
| Customers | Yes | 110.29 | 17.61 | 20.07 | 1 | 5 |

Count-enabled pagination adds one SQL statement without
an additional database checkout.

### Integration corrections

- Corrected invoice and customer-history payment separators.
- Reset stock movement pagination when report filters reset.
- Added customer-profile cache invalidation after POS checkout.
- Extended return-related cache invalidation to customer
  profiles, invoices and product collections.
- Corrected shared pagination test harness lint error.

### Outstanding acceptance

- Consolidated browser acceptance across all affected modules.
- End-to-end HTTP and browser performance measurements.
- Live PostgreSQL isolation verification for remaining modules.
- Live mutation and cache-refresh acceptance.
- Independent implementation review.
- Final owner acceptance.

This checkpoint does not authorize deployment or merge.
No schema migration or dependency change is included.
