# REV-005.A — Supplier Management and Financial Architecture

## Stage B review resolution — 22 December 2026

FULL bounded correction authorized by the owner's explicit S2-01/S3-01 request;
status REVIEW, not independent review or Stage B acceptance. Scope: supplier
edit API/profile confirmation and existing dialog recovery affordance; targeted
frontend tests; standalone read-only audit reconciliation runner and offline tests.
No backend API contract, migration, database writes, dependencies or finance changes.
Preserve existing uncommitted work and original committing integration FAIL report.

S2 acceptance: exact HTTP 200, validated snapshot/identity/code/status/version and
submitted visible fields; no-op keeps version, changed visible fields increment
once. Masked tax-only replacements may legitimately be no-ops; a masked read cannot
prove equality of full identifiers. Uncertain responses retain the draft, disable
repeat writes and read the current profile under existing session/permission/revision
guards. Failed recovery supports explicit read retry; no mutation replay. Existing
reactivation confirmation remains unchanged. Budget: unchanged successful PATCH
and invalidation flow; one recovery profile GET per uncertain save/manual retry.

S3 acceptance: pin local 127.0.0.1:55433/smb_pos_rev005_fresh, PostgreSQL 17,
restricted migrator and head 34e5ab9c7d21; interactive credentials, read-only
repeatable-read transaction and explicit rollback. Assert existing fixture identity,
states, seven exact audit events/metadata, two completed original registration
results and counter=1. Record source/evidence hashes, each assertion, final result
and process exit status. Owner executes manually; no database access in this batch.
Prior 913-test evidence remains historical; do not relabel it as new verification.
TEN-01/06, AUTH-01/03, TXN-04, AUD-01/02, SEC-04, TST-01/02 and REV-01 apply.
Reuse current approved UI components; no visual redesign. Fresh independent review,
Git baseline, historical CI and owner acceptance remain open.

Correction verification: focused frontend tests 125 passed in 7 files (10.24s),
read-only runner offline tests 8 passed (0.285s), TypeScript, changed-file ESLint
(0 errors/warnings) and git diff --check passed, all exit 0. Runner imports and
syntax verified offline; no database connection or write executed. First Vitest
attempt was sandbox-blocked before tests (exit 1); approved rerun passed. S2-01
implemented with targeted evidence; S3-01 runner prepared, live assertion evidence
pending owner execution. No combined 913-test rerun or new live acceptance claim.
Exact commands, changed files and manual reconciliation command are recorded in
Desktop/REV-005/REV-005-review-resolution.txt. The runner writes its own source
hashes, individual assertions and PASS/FAIL/exit status to the requested verified
reconciliation report only when the owner executes it.

## REV-005.B.3.8.1 — Supplier code database foundation

18 December 2026. FULL bounded implementation authorized by the owner's explicit
B.3.8.1 request; status REVIEW, not overall REV-005 completion. This section
records the current batch without changing earlier historical planning evidence.

- New additive revision `23d49a8b6e10`, parent `01c58d37578a` (inspected local
  migration graph, not a queried business database revision).
- Permanent database column `suppliers.supplier_code`; UUID primary key and
  relationships remain unchanged. Format SUP-000001, at least six digits,
  naturally expanding beyond 999999 up to the BIGINT limit; fail on exhaustion.
- One counter row per business. A restricted SECURITY DEFINER BEFORE INSERT trigger uses
  atomic INSERT ON CONFLICT UPDATE RETURNING. Counter advancement and supplier
  insertion share the caller's transaction; no ongoing supplier scans, MAX+1,
  record-count allocation, extra application query or connection checkout.
- Existing suppliers, including archived ones, are numbered by created_at
  NULLS LAST then UUID within each business. Counts seed counters only during
  this one-time backfill. Exclusive supplier lock prevents concurrent writes;
  the verified owner temporarily uses NO FORCE RLS under that lock, restoring
  FORCE immediately after backfill/counter seeding. RLS remains enabled for
  non-owners; row_security=off fails rather than silently filtering rows. Only
  the new column is updated. Lock timeout fails the migration instead of waiting
  indefinitely. Existing column/table name conflicts also fail atomically.
- Unique tenant/code constraint, NOT NULL, format constraint, immutable
  code/UUID/business triggers, delete/truncate guards and increment-only
  counter guards reserve committed codes permanently. Transaction rollback
  rolls back unpublished allocations; it does not retire an externally issued
  code. Archive leaves both row and reservation intact; reactivation untouched.
- New counters have enabled/forced tenant RLS, with policies restricted to the
  allocator owner. Runtime roles have no counter table or function EXECUTE
  privileges. Existing supplier RLS/grants are unchanged. Explicit caller-supplied
  codes are rejected.
- Registration already reserves its durable master-data request before the
  supplier INSERT and completes it in the same transaction. Replays return
  saved results without entering the allocation trigger. No result backfill or
  fingerprint changes. PostgreSQL concurrent replay proof remains pending.
- Deliberately database-only: the new column is not yet mapped into the Supplier
  ORM or response schemas. Existing inserts omit it and PostgreSQL generates
  it. ORM/API exposure belongs to a later approved batch; SQLite metadata tests
  are not represented as exercising this PostgreSQL trigger foundation.

Files: `migrations/versions/23d49a8b6e10_supplier_code_foundation.py`,
`tests/m1/test_supplier_code_foundation.py`, and this plan only for this batch.
Existing dirty supplier/frontend/requirements/AI-related work is preserved.

Correction review, 18 December 2026: the independent review identified that the
original runtime INSERT/UPDATE grants allowed advancement outside registration.
The owner authorized correction of this unapplied revision. The trigger now runs
as the existing restricted migrator, with fixed pg_catalog search_path, forced
row_security=on, exact trigger attachment checks and explicit tenant/active actor
membership validation before allocation. The membership check adds one bounded
SQL query inside the trigger; it adds no application request or checkout.

Role capability sources inspected offline: tests/foundation/m0_runner_recovery.py
and app/database/local_benchmark_guard.py. Both established migrators lack
CREATEROLE, superuser and BYPASSRLS. No new role is created. The function owner
is the existing migration/table owner, not a dedicated allocator role. Migration
preflight requires that restricted owner and rejects runtime role membership,
unsafe role flags, supplier TRIGGER or public-schema CREATE privileges. Effective
counter/allocator ACL checks fail closed if inherited privileges remain after
revocation. Existing backfill occurs before forced counter RLS is installed.

Offline correction evidence (all final commands exit 0):

```powershell
.\.venv\Scripts\python.exe -m unittest tests.m1.test_supplier_code_foundation -v
.\.venv\Scripts\python.exe -m py_compile migrations/versions/23d49a8b6e10_supplier_code_foundation.py tests/m1/test_supplier_code_foundation.py
.\.venv\Scripts\python.exe -m alembic heads
git diff --check
```

Historical pre-correction evidence: eight tests passed in 0.007s; this does not
verify the correction. Added security regression assertions first: 11 tests ran,
four failed as expected before the fix (exit 1). After correction, 11 tests passed
in 0.015s (exit 0). Tests render PostgreSQL migration SQL offline and
check backfill, allocation, bounds, immutability, RLS/grants, replay integration
structure and forward-only recovery. Single head: `23d49a8b6e10`. Syntax and
whitespace passed, including a direct trailing-whitespace check of these three
batch files (untracked files are not covered by git diff --check). No database
connection, migration or application suite run. The correction has not received
a separate independent implementation review.

Final compatibility correction (owner-authorized, 18 December 2026): the previous
row_security=off setting alone could not backfill forced-RLS suppliers. The
restricted table owner now uses NO FORCE only after ACCESS EXCLUSIVE locking,
and restores FORCE immediately after complete backfill and counter seeding,
before installing code guards. RLS is never disabled; no runtime policy/grant is
broadened. Alembic's existing transaction encloses the entire window; failure
rolls back both data and DDL. UUIDs and relationships are untouched.

Inspected c83d4e5f6071 identity policies: profile actor/tenant SELECT and business
tenant SELECT admit the allocator's exact active actor/business query even under
FORCE RLS. Added owner SELECT-privilege preflight for both tables. No existing
supplier trigger in prior migrations conflicts with the backfill; new code
guards are installed afterwards. Local/CI restricted migrator names remain
supported. Foundation recovery fixtures contain businesses/profiles, not suppliers;
post-upgrade supplier fixtures must provide active actor/business context and omit
supplier_code. No fixture or grant changes are included in this correction.
The historical m1_2_runner_enforcement.seed inserts suppliers without context at
its pinned c83d4e5f6071 revision, before this trigger exists. It remains suitable
as pre-upgrade backfill input; calling it after the new head requires adding
actor/business context in a separately scoped runner update.

Focused offline evidence for this final correction: regression-first run had
13 tests, one failure and one error (exit 1); final run of the same unittest
module with `-q` passed all 13 in 0.017s (exit 0). Python compilation, Alembic
heads (single head 23d49a8b6e10), git diff --check and direct batch-file whitespace
checks passed (exit 0). These supersede earlier correction test counts, not live
PostgreSQL evidence. No migration/database execution or independent re-review.

Before application/merge acceptance: independent SQL review; approved disposable
PostgreSQL fresh/populated upgrade with archived/tied-date fixtures; concurrent
first/subsequent allocations and same-key registration replay; failure rollback;
cross-tenant/missing-context and direct mutation/delete/truncate denial; runtime
counter SELECT/INSERT/UPDATE and allocator EXECUTE denial, inherited-ACL preflight
failure and successful runtime supplier INSERT despite revoked function EXECUTE; boundary
exhaustion; unchanged IDs/relationships and exact backfill reconciliation. Measure
registration cold/warm latency and verify no extra application checkouts. Live
performance and PostgreSQL execution are NOT RUN. No existing business database
access is authorized. Recovery is an approved additive correction; no automatic
downgrade or counter reset. Backup/restore must retain counters and supplier codes.

## Metadata and authority

- Date: 16 December 2026 (Asia/Karachi). Tier: FULL. Revision: r1. Status: **DRAFT — owner/accountant decisions and implementation approval required**.
- Inspection baseline: `fa735ad` (`Fix REV-003 CI migration sequencing and runtime fixtures`), branch `codex/m1-2-rls-tenant-context`.
- Authorization: owner's REV-005.A request authorizes inspection and this plan only. No application edits, installations, database operations or Git writes are authorized by this document.
- Scope owners: M05 supplier workflows; M04 shared financial posting; M03 stock; M08 accounting presentation; M09 reports. Revision numbers are not roadmap milestone numbers.
- Root AGENTS.md v2.0, frontend/AGENTS.md, PLANS.md and code_review.md apply. Existing `requirements.txt` changes and untracked REV-003 review/source exports are unrelated and preserved.
- Document 05 v1.0/doc-r2 and Document 06 v1.0/doc-r3 are accepted architecture/adaptable sequencing baselines. Master v2.3 and functional specifications v1.1/doc-r1 are review drafts; technical structural contracts do not grant blanket implementation approval. This plan proposes a bounded M3 financial-core/M4 supplier slice, not completion of those milestones.

## 1. Objective and current-state audit

Deliver reliable supplier registration and an AP foundation that can later serve customer receivables, without turning stock receipts into assumed debts or replacing existing checkout history. Findings below are source observations at the inspected commit, not newly executed runtime results. Paths are repository-relative; line numbers refer to this baseline.

| Area / exact reference | Existing capability | Gap or implication for REV-005 |
|---|---|---|
| `app/models/supplier.py:11`; `app/schemas/supplier.py:31` | Tenant supplier ID, name, contact, phone, email, address, notes, status; name/contact/phone/email/address all mandatory | Add nullable contact/address/tax/terms fields and category; name-only registration requires both schema and DB changes. Do not backfill invented contacts or a country into historical rows. |
| `app/routes/suppliers.py:16`; `app/services/supplier_service.py:27` | Tenant-scoped name search, active-only filtering, bounded limit/offset, total opt-in and stable ID tie-breaker | No payable balances, categories, dedicated profile or statements. Extend existing pagination; do not fetch all suppliers to compute balances. |
| `app/services/supplier_service.py:58`, `:91`, `:133`; supplier mutation routes | Authenticated create/edit/archive, archive preserves rows | No named supplier mutation permission or transaction-level epoch check here; update status is free text in `app/schemas/supplier.py:47`. Commit then refresh creates additional work. These are adoption blockers for new supplier workflows, not permission to broaden this planning task into fixes. |
| `app/models/product_supplier.py:10`; `app/services/product_service.py:432` | Existing many-to-many product/supplier relation; assignment requires products.update and tenant checks | Reuse IDs/relationships. ORM business_id is nullable while tenant-key migration strengthened live constraints: verify schema parity, not ORM alone. Association is not purchase cost history or preferred-supplier policy. |
| `app/models/stock_receipt.py:12`; `app/services/stock_receipt_service.py:39`, `:107` | Supplier-linked receipt, exact quantities/costs, server line/total calculation, deterministic product locks, receipt/items/movements committed together | No purchase obligation, payment, allocation, due-date or journal. Receipt service owns commit and is not reusable inside a purchase transaction without extraction. No durable receipt posting key or named purchase permission at this boundary. |
| `app/services/inventory_service.py:26`, `:55`; `app/services/stock_guard.py:12` | Opening helper locks before history checks; explicit cost/date, tenant business date, atomic product/SKU/opening, actor-isolated replay | Reuse guard and caller-owned helper pattern. Opening stock is physical inventory, not opening AP. Legacy receive/adjust services still own commits. No new receipt path may call them midway through a financial transaction. |
| `app/services/order_service.py:162`, `:172`, `:329`, `:399`; `app/models/payment.py:29`; `app/models/invoice.py:11` | Existing checkout transaction creates sales/items, inventory movements, order-bound payment, invoice and durable result | Payment requires order_id; it is not a general supplier disbursement. Recorded payment status is not proof of bank settlement. No AP/payment-allocation/journal tables found in the inspected model/service inventory. |
| `app/services/return_service.py:237`, `:282`; `app/models/return.py:11`; `app/models/refund.py` | Customer return eligibility, original line amounts, cumulative returns, restock/refund path | Customer return/refund records cannot represent supplier credit/refund. Preserve their contract; reuse precision/locking principles, not their sales-specific entities. |
| `app/models/posting.py:12`; `app/services/posting.py:32`, `:45`, `:89` | Durable tenant/operation/key claim, actor isolation, canonical hash, saved result and checkout/opening use cases | DB result check permits only checkout/opening operations and requires their typed result links. New operation names require additive constraints/FKs/policies; calling claim_operation with a new string alone will fail. |
| `app/auth/actor.py:31`; `app/database/tenant_context.py:29`; `app/services/product_service.py:24`; `app/auth/admin_policy.py:29`; `app/services/role_service.py:67` | Verified tenant/role/epoch, transaction-local tenant context, shared business guard for product/opening mutations, exclusive admin guard and epoch increment on grant change | Reuse this protocol. The checkout authorization helper is older and does not itself compare actor.session_epoch; do not copy it as the financial authorization contract. Dedicated supplier/finance permissions and grant policy need approval. |
| `migrations/versions/b72c3d4e5f60_tenant_consistent_keys.py:21`; `c83d4e5f6071_enforce_tenant_rls.py:28` | Supplier, product links, receipts, movements and sales covered by tenant FK/RLS foundations and restricted history writes | All new finance tables, indirect children, typed links and reporting queries must receive equivalent protection in their own migrations. Existing protection does not cover a new table automatically. |
| `app/models/business.py`; `app/services/business_time.py:48`, `:57`; `app/services/report_service.py:28`, `:32` | Tenant currency/timezone and business-date utilities exist | Existing report range helpers use UTC day boundaries. New AP reports must use business timezone; altering all old reports is separate scope. Persist currency/date/timezone snapshots rather than relabeling historical money. |
| `app/services/report_service.py:147`, `:217`, `:557`, `:572` | Sales/refund/payment summaries, bounded inventory report; current inventory quantity × Product.cost_price | This is catalogue-cost estimation, not historical valuation or COGS. It cannot establish gross profit/P&L or supplier payable balances. Receipt totals cannot be summed as AP. |
| `frontend/app/(app)/suppliers/page.tsx:43`, `:97`; `_components/supplier-form-dialog.tsx:35` | Debounced server pagination, green controls, create/edit modal, in-flight submit guard and retained form state on failure | Dedicated registration/profile pages and financial views absent. Required contact fields must change. Supplier permissions must fail closed in UI as well as backend. |
| `frontend/components/ui/{button,field,dialog,feedback,table,skeleton,catalog-pager,party-picker}.tsx`; `frontend/lib/pagination.ts`; products `_components/catalogue-picker.tsx` and `_lib/product-recovery.ts` | Reusable form, table, picker, pagination and recent product recovery patterns | Reuse after contract review; do not copy product-specific recovery as a proven durable finance workflow. No fake attachment uploader/custom-fields tab. |
| `frontend/app/(app)/layout.tsx:181`; `frontend/components/query-provider.tsx:13`; `frontend/components/session-cache.ts:92` | Session-scoped query client, cancellation/retirement and delayed-response generation checks | Supplier query keys currently rely on scoped provider. Add identity/party/filter/as-of dimensions for new finance data; preserve generation protection, do not infer a cache leak solely from the local supplier key. |

### REV-003 evidence and cross-revision gates

The current repository supersedes the earlier uncommitted C2 handoff in this conversation. Do not treat old checklist entries as the latest implementation state.

- REV-003 plan E2 records 223 backend + 4 foundation + 170 frontend tests, TypeScript, lint (0 errors/10 warnings), build (23 pages), and revision `1b2c3d4e5f60`. Historical recorded evidence, not rerun here.
- The ignored local artifact `tests/foundation/.m0-backups/rev003-c3-acceptance-20261216-103220.json` exists and was read without database access: status PASS, 17 scenarios, seven performance flows with five cold/thirty warm samples each. Warm median/p95 in milliseconds: opening 23.67/33.47, combined product/opening 31.12/38.31, replay 12.85/15.40, ordinary product 14.86/17.13, list 23.37/32.68, search 34.32/36.86, attribute create 9.50/10.92. Each records one service checkout; SQL counts respectively 9/14/5/8/2/2/4. These are service/database timings, not HTTP/browser latency or REV-005 budgets achieved.
- Artifact inventory count rises from 100,006 to 100,136 during acceptance; unknown historical openings remain 3,000. Whole-ledger hashes therefore differ. Count preservation alone is not exact historical row reconciliation. E3.3 records local restore success with counts/RLS/constraints but exact restored-row reconciliation still outstanding.
- Owner now reports **all 15 CI jobs green**. Workflow `.github/workflows/m0-ci.yml:395` includes the fresh-installation runner; HEAD contains later CI fixture/sequence fixes. Treat the green result as owner-reported evidence superseding “CI pending,” but do not invent a CI run ID, SHA association, job logs or an independent rerun. Link exact CI evidence at implementation kickoff.
- Before financial integration: confirm the accepted commit/run, reconcile fresh/upgrade/restore evidence and remaining historical runner compatibility, and complete independent critical-path review. Full HTTP/browser performance and any unresolved browser-authentication acceptance remain release gates. None blocks drafting this plan; supplier-master implementation can proceed after its own approval while finance remains gated.
- Variants, unit conversions, tax/discount policy, GL treatment of opening stock, images/custom fields and ordinary-product durable retry limitations remain distinct. AP work must not silently claim those REV-003 requirements complete or fabricate their accounting consequences.

## 2. Bounded scope and expected files

Proposed delivery covers supplier master/category/profile, direct purchase recognition and receipt linkage, AP openings, manual supplier payments, selected/FIFO allocations, unapplied advances/credits, source-linked returns/refunds/reversals and AP statements/reconciliation. A–F below are stages of this revision; **REV-005.A currently authorizes only this audit/plan**.

No new dependencies, services, message broker, AI, currency conversion, generalized workflow engine, arbitrary user journal entry UI, payment gateway, full accounting application or document-storage infrastructure. Separate PO/partial-receiving, revolving limits and installment engines remain requirement dependencies, with their delivery disposition requiring owner approval rather than silent removal.

Expected implementation inventory (proposed, not staging authorization):

- Extend `app/models/supplier.py`, `app/schemas/supplier.py`, `app/routes/suppliers.py`, `app/services/supplier_service.py`; new supplier category model/schema/service/route alongside existing catalogue conventions.
- New bounded `app/models/financial*.py`, `app/schemas/financial*.py`, `app/services/financial*.py`, purchase/source link and supplier return modules; exact filenames fixed per approved stage. Internal finance posting functions accept an existing transaction.
- Extend `app/models/posting.py`, `app/services/posting.py`, `app/services/stock_receipt_service.py`, relevant inventory helpers, permission catalog/admin allowlists and additive Alembic revisions. Existing checkout/return schemas and effects remain regression contracts.
- Extend supplier frontend API/types/table; add `/suppliers/new`, `/suppliers/[id]`, `/suppliers/[id]/edit` and approved finance child forms; reuse shared UI, scoped query provider and precision helpers. Do not enable a tab/action until its backend stage passes.
- New focused unit/API/PostgreSQL/concurrency/frontend tests under existing test infrastructure; extend `.github/workflows/m0-ci.yml` only as needed for these guarded checks. Update this plan with exact commands/evidence, not unrelated source exports.

## 2a. Requirements and visual traceability

Sources: Master v2.3; 04D/04E/04H v1.1; TS-03/04/05/08/09 v1.0 structural revisions; Document 05 sections 8, 11, 15, 21; accepted Document 06 sections 3, 6 (M3/M4), 7. The owner's current brief supplies this planning scope; proposed behaviors below still need implementation approval.

| Plan ID / requirement | Source and technical ownership | Stage / acceptance |
|---|---|---|
| S01 Name-only supplier, optional identity/contact/tax/location/terms/status | Owner brief §2; MPR-08; 04E.2; TS-05 M05-F02 | A/B; AC01–03 |
| S02 Optional category, inline creation, search/filter/page | M05-F01/F02; REV-001 and REV-004 shared patterns | B; AC01/04/15 |
| F01 Cash/credit purchase, one liability and one stock effect | MPR-07/08; 04D.3/4; 04E.3; M04-F01/F02; M05-F05/F06/F08; TS-03 | C/D; AC05/06/10 |
| F02 Full/partial/multi-obligation payment and selected/FIFO allocation | Owner §3; M04-F03/F04; M05-F10/F11; M08-F03 | C/E; AC07–10 |
| F03 Advances, unapplied credits, opening AP | MPR-08/12/13; 04D.3; M04-F05/F06; M08-F06 | C/E; AC07/11 |
| F04 Supplier returns, credit, refund, reversal | MPR-07/08/11–13; M04-F08; M05-F12/F13/F14 | D/E; AC12/13 |
| R01 Statements, aging, dated reconstruction and reconciliation | MPR-15; M04-F09; M05-F15; TS-09 read models | F; AC14/15 |
| X01 Tenant/permission/session/precision/concurrency/recovery | MPR-02/17–19; AGENTS TEN/AUTH/MON/TXN; Document 05; existing REV-003 controls | All; AC03/09/10/16 |
| X02 Reusable AR/accounting foundation without competing postings | MPR-09/12–15; TS-04/06/08; Document 06 M3 before M4/M5 integration | C; AC06/14/16 |

Visual inspection on this date used private module-05 `Screenshot (535).png` (category modal), `Screenshot (536).png` (supplier list), and full-page `...vendors-addvendor-2026-11-28-15_48_10.png`, `...settlements-addsettlement-2026-11-28-15_49_16.png`, `...vendorrefund-addvendorrefund-2026-11-28-15_49_37.png`, beneath `.local-only/pos-references/screenshots/module-05/`. Public provenance: `docs/references/module-05/README.md`; accounting cross-reference: module-08 index.

Reuse familiar search/filter/action placement, compact sectioned forms, category “+”, allocation tables and Back/Save and Edit/Save. User requirement overrides reference-required category/account: only supplier name is mandatory for registration. Keep the existing green brand; do not copy purple branding, records, screenshots or sensitive values into committed artifacts. Profile/aging/opening-balance layouts below are proposed original designs; screenshots do not establish settlement or accounting policy.

## 3. Decisions requiring approval

| Decision | Recommendation / alternatives / impact | Approval gate |
|---|---|---|
| D01 Recognition and account mapping | Approve balanced journals for every new AP event. Define purchase invoice versus receipt recognition and inventory/GRNI/purchase accounts; never infer AP from a receipt. Start with direct combined purchase/receipt after mapping approval; defer separate-timing automation if desired. | Accountant + owner before C/D |
| D02 Cost/tax/rounding | Reuse exact arithmetic; approve base-currency scale, purchase tax/discount order, recoverable tax, rounding and landed costs. Weighted-average versus FIFO inventory costing remains a separate decision; FIFO payment allocation is unrelated. | Before affected purchase/return posting |
| D03 Cash/bank evidence | Approve which authorized manual records affect accounts, payment methods, bank pending/cleared handling and reversal evidence. No external settlement verification is claimed. | Before E |
| D04 Allocation priority | Support explicit selected amounts and FIFO. Propose FIFO by obligation effective date then stable ID, not “oldest due” disguised as FIFO. 04D proposes oldest-due-first: choose exact priority, due-date ties and default mode explicitly. Allocation order and lock order need not match. | Before E |
| D05 Advances/credits presentation and mapping | Keep gross payable, paid advances and supplier credit separately. Recommend separate control asset balances for unused advances/credits, with allocation clearing them against AP; accountant may prefer an AP debit-balance presentation. Use one approved mapping consistently. | Before C/E |
| D06 Opening/cutover and corrections | Approve cutover date, supplier-level opening detail, due dates/aging for unknown history, offset account, evidence, approvers and duplicate key scope. No fictitious purchases and no guessed due dates. | Before opening posting/data import |
| D07 Effective dates and periods | Propose today-only business-local posting initially; authorized AP cutover opening is an explicit exception. Define backdating, closed-period reversal date and recorded-at cutoff semantics before enabling exceptions. | Before C/E |
| D08 Permissions and approvals | Proposed named permissions below; approve Owner grants, employee delegation, view-cost/balance restrictions and requester/approver separation for openings/refunds/reversals. Do not substitute products.update for financial authority. | Before B/C |
| D09 Supplier identity/status | Preserve duplicate supplier names (warn rather than reject); category names normalized unique within tenant. Recommend UI “Inactive” maps to archived for compatibility; block new purchases, allow authorized settlement/history. Define reactivation and tax-ID duplicate policy. | Before B |
| D10 Terms and aging | Simple due-date/day terms first, snapshot at purchase; aging by due date in business timezone with separate unknown-due bucket. Approve bucket boundaries and credit/refund effect on aging. | Before D/F |
| D11 Purchase source and return exceptions | Approve duplicate supplier-invoice normalization/exception handling, one invoice per delivery, whether paid/inactive supplier refunds are allowed, original-cost/source eligibility and handling of received-but-uninvoiced returns. | Before D/E |
| D12 Scope boundaries | Confirm sequencing/deferment of PO/partial receipts, revolving credit/installments, attachment/custom-field infrastructure and full AR/GL conversion. The plan preserves their requirements but does not implement their policies. | Stage A scope approval |

CNIC/NTN/STRN are optional identifiers, stored as bounded strings (leading zeros preserved), not proof of registration/compliance. No tax rates, statutory format claims or tax-verification service are introduced here. Mask identifiers in lists and audit only necessary changes; retention/export access must be approved before use with real personal information.

## 4. Proposed architecture and data model

### 4.1 One financial posting authority

Recommend a **small shared financial core with balanced journals from its first AP posting**, rather than an AP-only running balance followed by a second accounting engine. An AP-only shortcut duplicates recognition rules when journals arrive; rebuilding existing sales into a full GL now is unnecessary scope. One authoritative transaction writes immutable domain records plus their journal representation. Reconciliation detects defects; it is not an asynchronous mechanism for eventually making money agree.

Supplier workflows call this core; TS-03 owns stock movement creation. Full accounting screens are deferred. Existing `payments`/`refunds` remain legacy order-specific evidence until a later explicit adapter migration. New supplier disbursements are not inserted with fake order IDs. No event appears in both old and new financial totals: future legacy bridges require a unique typed legacy-source link and one-time import/cutover boundary.

Distinguish six facts: purchase/invoice recognition; physical receipt; AP obligation; recorded/settled funds; cost/valuation event; expense recognition. A receipt does not automatically prove liability or payment. Allocation does not move cash. Payment does not create a second purchase/expense. Opening AP does not move stock. No manual journal may bypass AP control-account reconciliation.

### 4.2 Proposed bounded entities

All new entities: business_id, UUID, tenant-consistent composite FKs, UTC recorded timestamp and actor; effective date/currency/policy snapshots where financial. Posted rows append-only; mutable drafts carry expected version. New tables receive RLS USING/WITH CHECK and least-privilege runtime grants in the same migration. Logical names below are proposed.

| Entity | Fields/constraints and reuse |
|---|---|
| suppliers (extend) | Name required/trimmed/1–255; nullable category, contact, primary/alternative phone, email, CNIC/NTN/STRN, address/city/province/country/postcode, tax-registration state, terms and notes. New registration defaults country to Pakistan (`PK`) while allowing change; historical unknown country stays unknown. Status server allowlist; optimistic version. No editable balance field. |
| supplier_categories | Tenant/name/status/version; normalized unique category name and tenant FK. Archive preserves existing supplier links; new selections require active category. Inline create is separately authorized and idempotent. |
| financial_parties | Minimal typed link to supplier; future customer link supported with exactly-one-source check and tenant FK. Do not merge supplier/customer masters or assume the same name is one legal party. One guarded party row serializes financial exposure and allocations. |
| purchase_documents / purchase_lines | Draft/post lifecycle, supplier, invoice reference, currency, effective/due date, agreed quantity/unit/cost and approved tax/discount snapshots; server totals; unique source recognition. Typed links to existing receipt lines, with quantity caps, prevent duplicate stock. |
| financial_obligations | Direction AP (future AR), party, immutable principal/currency/due-date snapshot, typed purchase or AP-opening source, posting ID. Outstanding is derived, never a user-owned balance. Unique source/recognition kind. |
| financial_payments / payment_events | Supplier funds out or refund in; account/method/reference/amount/effective date; approved recorded/settled/reversed transitions represented by immutable events. New AP scope only. External intent/callback machinery deferred until separately approved. |
| financial_credits / funding sources | Typed supplier credit, paid advance or approved opening credit; original amount and source links. A payment's unapplied portion is derived from its funding source and usage, not an additional cash record. |
| financial_allocations / allocation_reversals | Funding source → obligation, positive exact amount, same party/tenant/currency, effective date, unique reversal link. Cap cumulative use by source available and obligation outstanding under lock; source may also be consumed by an authorized refund, never both. Append reversal, do not decrement history. |
| financial_accounts / mappings | Minimal tenant cash/bank/AP/advance/credit and approved recognition/opening/return mappings. No per-supplier account setup required to register a supplier. Protected control accounts cannot receive unrelated manual postings. |
| financial_postings / journal_lines | One typed source event and operation result, effective date, currency, recorded_at, sequence and reversal_of; ≥2 lines, exactly one positive debit/credit per line, finite amounts and debit=credit at commit. Deferred database validation plus service checks; immutable after posting. Counter is transactional, not MAX+1. |
| financial_openings / typed source links | Separate AP/advance/credit opening document, cutover/reference/approval and original evidence metadata, no fabricated purchase/receipt. Typed FKs or explicit link tables, never unchecked `(type,id)` pointers. |
| audit events | Append-only tenant actor/requester/approver/source/reason and safe field changes in the posting transaction. Reuse existing audit pattern; extend action validation deliberately rather than hiding finance events as admin role events. |

Use existing `posting_requests` for durable claims/results after an additive, backward-compatible operation/result constraint extension. Link new financial operations to financial_postings or a typed operation-result relation; retain existing checkout/opening branches and RLS. Avoid a second idempotency table. General-purpose attachments/custom-field JSON is not added as an unvalidated placeholder; future typed document metadata and approved storage/schema can attach to stable supplier IDs.

### 4.3 Transaction protocol and database invariants

1. Validate strict schemas, finite Decimal amounts, approved scale and UUID key; derive tenant/actor from verified session. No client totals, balance, status or approval attribution accepted as authority.
2. In one transaction, use the established shared business/configuration guard to revalidate active membership, role, epoch and all required permissions; admin revocation uses the conflicting exclusive guard. Claim durable key and compare canonical input. For replay, reauthorize then return the original committed snapshot before current-date/source eligibility checks.
3. Guard party and source documents, then lock product IDs deterministically where stock is involved, then obligations/funding sources by stable IDs, then account/period/counter guards before child inserts. Include composite FK/unique-index locks in the measured lock map. Current opening and checkout claim/business order differs; do not introduce a new waiting cycle or silently reorder existing checkout. Confirm the exact shared ordering against Document 05 §8/§21 with PostgreSQL tests before purchase integration.
4. Re-read committed balances and returnable/receivable quantities. Compute selected/FIFO allocation on the server under the party guard. Bound allocation lines; if the entire intended allocation cannot fit the approved cap, reject or require explicit narrower selection, never silently allocate only the first UI page.
5. Flush source, stock, obligation, funds, allocations, journal, audit and completed operation result; commit once. Extract receipt/movement transaction-owned helpers first. No helper commit, network call or provider request under these locks.
6. Retry the entire transaction for 40001/40P01 with bounded attempts/backoff and the same key, subject to current authorization. On uncertain response, resolve the key and original result; no new-key retry. Preserve changed-payload 409 and actor isolation.

Database controls include numeric finite checks (including PostgreSQL NaN), positive quantities/amounts, allocation/reversal caps with parent locking, posted-history mutation rejection, journal balancing at commit, unique source/event posting, cross-tenant/currency prevention and no-negative available credit. Test direct runtime SQL as well as services; service checks alone are insufficient. If enforcing aggregate allocation caps requires a trigger/procedure, include it in the approved stage's SQL review; no unrestricted SECURITY DEFINER shortcut.

### 4.4 Financial examples and reconciliation

Illustrative no-tax values only, using a two-decimal configured currency; account mappings are **proposals subject to D01/D02/D05**. They do not set tax or inventory-cost policy.

| Event | Domain effect | Proposed balanced journal effect |
|---|---|---|
| Credit purchase 100 | One obligation 100; receipt only if physically received | Dr approved purchase-recognition account 100 / Cr AP control 100 |
| Pay 60, allocate all to that purchase | One payment 60, one allocation 60; outstanding 40 | Payment Dr supplier-advance control 60 / Cr cash/bank 60; allocation Dr AP 60 / Cr advance control 60, atomically. Can compact journal lines without deleting source traceability. |
| Cash purchase 100 | Obligation/payment/allocation 100 in the same transaction, outstanding zero | Purchase recognition above plus payment/allocation; cash decreases once, purchase recognized once |
| Pay 150 against obligations 100 and 30 | Allocate 100 + 30; remaining paid advance 20 | Dr advances 150 / Cr cash 150; Dr AP 130 / Cr advances 130 |
| Apply old advance 20 to a later purchase | Allocation only; no new payment | Dr AP 20 / Cr advances 20; no cash line |
| Supplier credit 25, not allocated | Separate credit source; no cash or duplicate stock effect | Dr supplier-credit control 25 / Cr approved purchase-return/recognition account 25; actual inventory reversal cost/variance is governed separately |
| Allocate credit 25 | Reduce obligation and unused credit by 25 | Dr AP 25 / Cr supplier-credit control 25 |
| Supplier refunds unused credit 10 | Consume 10 of the credit; money received once | Dr cash/bank 10 / Cr supplier-credit control 10 |
| Opening payable 80 | Dated opening obligation, no purchase/stock/payment | Dr accountant-approved opening offset 80 / Cr AP 80 |
| Reverse posted payment/allocation | Linked reversal chain restores availability/obligation; original rows remain | Exact inverse journal effects under approved effective date/period; cannot reverse a source while leaving downstream use valid |

For the proposed separate control mapping: outstanding payable = sum original obligations − effective allocations + allocation reversals; unapplied advances/credits = eligible source amounts − effective allocations − refunds + linked reversals. **Net amount owed = outstanding payable − unapplied advances − unapplied credits.** Never clamp the net to zero or show advances as negative purchase invoices. AP control equals gross outstanding; advance/credit control assets equal their unused amounts. Reconcile all three and their net, per party/currency/as-of cutoff. If D05 selects a different mapping, revise these equations/journal examples together before implementation.

An allocation is represented once in financial totals: do not add both its journal and its subledger amount to the same balance. Purchase summary counts recognition documents, payment summary counts money events, and a return credit does not cause another physical return. Posted source totals, party identity/currency and policies are snapshotted; supplier edits never rewrite statements.

### 4.5 Reporting and query design

- This slice supports supplier current/as-of balances, overdue/aging buckets, purchase/payment/credit summaries, AP reconciliation and supplier-scoped cash/bank movements. Reports explicitly state their cutover date and coverage.
- Global cash/bank balances require integrated openings and all money writers. Historical inventory valuation/COGS requires a cost-event policy and legacy reconciliation; gross profit then needs complete sales/returns and cost snapshots. Expenses, depreciation/accruals and other income are prerequisites for credible P&L. Do not label partial supplier data a full general ledger or profit report.
- Store effective_date plus recorded_at and immutable posting order. “As of D” reconstructs effective events through D; reproducible “as known at T” also applies recorded-at cutoff T, including reversals/allocations. Freeze the read watermark for a paginated statement; compute its brought-forward balance before page offset, never from only the current page. Backdated events do not silently alter a previously frozen report.
- Build bounded set-based reads. Supplier list selects the page once, then joins grouped obligations/allocations/funding for those IDs; count separately if needed. For balance sorting/filtering, aggregate tenant-wide before ordering/paging or use a tested projection—never sort a page locally. Aggregate each child source before joins to avoid payment × line multiplication. Full filtered totals are separate from page totals.
- Initial indexes: suppliers `(business_id,status,name,id)` and `(business_id,category_id,name,id)`; obligations `(business_id,party_id,due_date,id)` and source uniqueness; allocations `(business_id,obligation_id,effective_date,id)` and `(business_id,funding_source_id,effective_date,id)`; postings/journal `(business_id,party_id,effective_date,id)` via the appropriate header/link; payment/credit source links; account/effective-date indexes. Profile actual queries before adding more. Substring/trigram extension is not assumed installed/approved; preserve bounded existing search initially and evaluate plans.
- Start with indexed immutable facts and grouped reads. A balance projection is allowed only on measured need, updated in the same posting transaction and rebuildable/reconciled from facts. No mutable supplier.balance authority, per-row API/SQL calls or periodic eventually consistent money cache.

## 5. API, permissions and frontend contracts

Proposed names and paths below require stage approval; existing endpoints remain compatible where possible.

| Contract | Behavior |
|---|---|
| GET `/suppliers` | Retain limit/offset/include_total; add category/status/approved search fields and `include_balances`. Explicit totals, currency, as_of and coverage; balances omitted/redacted when permission absent, never misleading zero. Bound limit ≤100 and deterministic sorting. |
| POST `/suppliers`; PATCH `/suppliers/{id}` | Name-only creation; bounded optional strings, blanks normalized to null; PATCH distinguishes omitted from explicit null. Version conflict 409 for edits, enum status, idempotent creation to prevent ambiguous duplicate registration. |
| Supplier categories list/create/edit/archive | Bounded lookup, inline creation permission, normalized uniqueness and archived-reference preservation. Reuse catalogue service patterns, not product category records. |
| GET `/suppliers/{id}` and `/.../{purchases,payments,returns,ledger,statement}` | Permission-scoped header and paginated child contracts; effective range, watermark and decimal strings; no eager all-tab fetch. |
| POST `/purchases/{id}/post`; `/supplier-payments`; `/supplier-allocations` | Strict source input, UUID key, server totals and eligible funding; explicit allocation mode/IDs/amounts; immutable response includes source/posting IDs and snapshots. Preview is advisory and revalidated. |
| POST `/supplier-openings`; `/supplier-credits`; `/supplier-refunds`; source `/reversals` | Require approved effective date, reason/source and action-bound approval where required; source uniqueness and cumulative caps. No generic posted-record PATCH/DELETE. |
| GET `/posting-operations/{operation}/{key}` | Proposed authenticated tenant/actor-scoped recovery of approved operation types, same permissions as original result; no leaked existence across actors. No-store on sensitive success/denial and mutation results. |

Proposed permissions: `supplier.read/create/update/archive`, `supplier.category.manage`, `supplier.balance.read`, `purchase.post`, `supplier.payment.record`, `supplier.allocate`, `supplier.opening.post`, `supplier.return.post`, `supplier.credit.post`, `supplier.refund.post`, `financial.reverse`, `supplier.statement.export`. Align naming with TS proposals during D08; extend admin grant allowlists and protected Owner provisioning explicitly. Approvals are not a boolean in a request: bind actor, source, payload hash, reason and single-use approval to the transaction. Do not build a parallel authorization system.

UI proposal:

- Listing: search, category/status filters, Add Supplier; name/contact/category/status and permission-visible outstanding/advances/credits/net columns; sortable headers, aligned numbers, server totals and pagination. Do not show “0 payable” for unknown legacy coverage.
- Dedicated registration/edit: identity/contact, address, tax details, terms/notes sections; name alone required; country defaults Pakistan for new forms; category picker with inline “+”. Back, Save and Edit, Save. No external geocoder or exposed attachment/custom-field controls until infrastructure exists.
- Profile: overview and lazily loaded Purchases, Payments, Returns, Ledger, Statements. Separate payable, advances, credits, net and unknown/unreconciled coverage; active/inactive state retains history. Gate unfinished tabs instead of rendering fake summaries.
- Payment: supplier/account/method/date/reference/amount, available funding and outstanding document table; selected or approved FIFO preview; explicit allocated/unapplied totals and confirmation. Amounts stay decimal strings; use server previews, not JS floating-point financial authority.
- Opening: dedicated dated reconciliation entry with evidence reference, payable/advance/credit type and required approval; not an “opening balance” field in supplier registration that silently posts finance.
- Shared skeletons, field errors, feedback, confirmations, keyboard/focus, tablet/mobile layout and 150–200ms transitions. Disable duplicate submissions; retain entered values after failures. Ambiguous mutation retains the same request key and original payload for status lookup/replay, including reviewed reload recovery. Do not place sensitive financial payloads in persistent browser storage without approved retention/security design.
- Scoped query keys include identity generation, party, filters/date/currency/watermark; abort and reject delayed results on logout/revocation/switch. Mutations invalidate relevant supplier summary, ledger and list once; do not refetch every tab. Backend remains authoritative if a control is hidden.

## 6. Migration, historical data and recovery

1. Reverify approved HEAD/migration graph at implementation start. Baseline evidence identifies `1b2c3d4e5f60`; this planning session did not query the database. Add new Alembic revisions only; do not change applied migrations.
2. Expand supplier columns and nullable existing contact fields, add category/version constraints and permissions with RLS/grants. Preserve supplier IDs, names and relationships. Do not impose supplier-name/tax-ID uniqueness on unknown historical duplicates without review. Country default applies to new entries, not historical inference.
3. Add financial tables, validated tenant FKs, immutable histories, atomic constraints, typed links and compatible posting operation branches. Old checkout/opening behavior must pass fresh/upgrade tests unchanged. No source-to-journal conversion of legacy sales/payments in this revision.
4. Inventory existing supplier receipts/amounts/references and legacy unknowns read-only. They are **not evidence that the supplier remains unpaid**. Owner/accountant approves reconciled opening obligations/advances/credits at cutover; preserve provenance and unresolved differences. If itemized historical obligations are imported, exclude those amounts from aggregate openings and enforce an import/source uniqueness key.
5. New direct purchase/receipt writes exactly one physical receipt and one obligation. When linking a pre-existing receipt, validate tenant, supplier, source quantities and prior recognition; do not create another movement. No automatic purchase cost backfill from current product prices.
6. Verify guarded backup manifest/checksums, restore on an independently approved disposable target, exact row reconciliation and runtime permissions before rollout. Forced RLS backup coverage must be explicit; no disabling RLS or granting runtime bypass for convenience. Local benchmark and disposable CI authorization remain scoped; production requires separate authorization.
7. Forward recovery: pause affected posting entry points, preserve committed records/keys, diagnose and deliver an additive correction revision or linked business reversal. Never automatic downgrade, counter reset, destructive table replacement or historical journal rewrite. Application rollback is allowed only if old clients cannot write incompatible new financial states. Restore is disaster recovery after reviewed reconciliation, not routine undo of posted money.

## 7. Acceptance criteria and performance budgets

| ID | Required automated/manual evidence |
|---|---|
| AC01 | Name-only registration; optional blanks/nulls/lengths; Unicode and leading-zero identifiers; country default only for new entries; inline category duplicate/permission handling. |
| AC02 | Edit version conflict; status allowlist; inactive supplier keeps references/history; approved settlement of old debt works while new purchase is blocked. |
| AC03 | Every route/service rejects missing permission, stale epoch, inactive membership, platform misuse, swapped tenant/party/account/source IDs; actual restricted-role RLS and pooled-context tests. |
| AC04 | Stable pages/counts/search/category/status; no duplicate suppliers from joins; balances/as-of metadata and full-filter totals correct; no cost/identifier disclosure without permission. |
| AC05 | Cash/credit/partial purchase: one receipt leg, obligation, approved journal and payment/allocation; existing receipt attachment does not restock; duplicate source/key cannot repost. |
| AC06 | Every journal balances at commit; reject direct SQL nonfinite/unbalanced/cross-tenant/unmapped writes; exact line/total/currency precision; rollback includes stock, numbers, obligations, allocations, journal, audit and claim. |
| AC07 | One payment across two obligations; selected/FIFO priorities/ties; partial/overpayment advance; future advance application without cash duplication; bounded allocation rejection rather than page truncation. |
| AC08 | Concurrent allocation/payment/refund cannot overuse a source or settle an obligation twice; repeat reversal cannot restore availability twice. Assert database facts and control-account reconciliation. |
| AC09 | Identical concurrent keys replay, changed payload 409, actor isolation, delayed response/reload recovery, commit uncertainty, midnight replay; unique source prevents duplicates under different keys. |
| AC10 | Deterministic product/party/account locks; purchase versus checkout/receipt/return and revocation/period change; bounded deadlock retries and complete transaction rollback, including failures after each flush. |
| AC11 | AP opening has evidence, cutoff, approval and zero stock/purchase/payment effects; no double import; unknown due dates stay explicit; credit opening does not masquerade as invoice. |
| AC12 | Return physical quantity and credit independently controlled; cumulative received/returned caps, original source valuation rule, paid/unpaid cases and no duplicate restock/credit. |
| AC13 | Credit refund limited to unused credit/advance; reversals preserve originals and unwind dependent allocations with proper approval/period; cash moves exactly once. |
| AC14 | Effective-as-of plus recorded cutoff replay; opening/running/closing statement totals independent of page size; due-date aging; AP/advance/credit controls tie to subledgers; sales remain unchanged. |
| AC15 | Small/large fixture query budgets, PostgreSQL plans, independent SQL/read-model reconciliation, HTTP/browser timings; error, loading, empty, keyboard, responsive and revoked-session UI states. |
| AC16 | Fresh/populated migrations and exact restore reconciliation; old checkout/invoice/customer returns/opening/product suites; no sensitive artifacts; independent review and owner/accountant acceptance. |

Proposed measurable budgets (approve in stage A): five cold and thirty warm samples per representative service/API/browser flow, reported separately; cold means fresh client pool/cache, not a claimed cold PostgreSQL server. Record p50/p95, HTTP requests, SQL statements, connection checkouts, fixture sizes and environment.

- Supplier page/profile/statement: warm median <2s, p95 <3s. Search/inline category: median <1s, p95 <2s. Payment/purchase/opening/reversal: median <2s, p95 <3s for ≤25 purchase lines / ≤50 allocations; larger contract cap 100 subject to testing, never unbounded.
- One supplier-list HTTP request; at most one active-tab request and lazy category lookup. One posting service checkout/transaction; complete authenticated HTTP target ≤2 checkouts where identity and posting currently use separate sessions. Reads should reuse the verified request session where possible.
- Supplier page including count/balances: ≤3 domain SQL statements, independent of page size; total SQL includes separately reported identity/context overhead. Statement page/opening/closing aggregates ≤4 domain statements. No per-supplier or per-line read loop; posting write statements may scale O(lines) with batched writes, but authorization/source reads must not.
- Benchmark 100 and 10,000 suppliers, 100,000 obligations/payments and skewed high-volume suppliers, plus the existing 3,000-product baseline. Add EXPLAIN (ANALYZE, BUFFERS) under guarded synthetic PostgreSQL only. Query counts must not grow with the number of suppliers returned. Balance sorting has a separate full-tenant aggregate budget.
- Concurrency: bounded 2–8 writers, deterministic synchronization, lock/statement timeouts; measure contention and retries. Never remove permission/locking/reconciliation to meet a target. Budgets are proposed acceptance, not results.

## 8. Implementation stages A–F and estimates

Estimates are focused engineer-days for one experienced primary engineer with AI assistance plus scheduled independent review; accountant/owner waiting time is additional. Re-estimate after C from measured velocity. They are not promises of financial readiness based on code-generation time.

| Stage | Deliverable / dependency / review gate | Estimate |
|---|---|---:|
| A — Contracts and decisions | This audit/plan; reconcile accepted REV-003/CI evidence; approve D01–D12, posting examples, scope and permissions; freeze first financial slice. No implementation until approved. | 2–3 |
| B — Supplier master | Additive master/category migrations, permission/epoch enforcement, dedicated create/edit/list/profile shell, server pagination and master audit; no unsupported finance controls. Can ship independently after its acceptance. | 3–5 |
| C — Shared financial foundation | Typed parties/accounts/sources, obligations/funding/allocations, balanced journals, periods, reversal/audit/idempotency constraints and exact reconciliation; PostgreSQL concurrency/upgrade gates. | 6–9 |
| D — Purchasing and inventory integration | Extract receipt helpers, direct purchase/receipt/obligation composition, existing-receipt linking, supplier source returns; preserve checkout. Requires recognition/cost/tax decisions. | 5–8 |
| E — Supplier settlement workflows | Full/partial payments, selected/FIFO allocation, advances/credits, approved openings/refunds/reversals and recovery UI; dependent source caps and permissions. | 5–8 |
| F — Statements and closure | Profile tabs, aging/as-of reports, query/HTTP/browser budgets, migrations/restore/reconciliation, cross-module regression, independent review and handover. | 4–6 |
| Total | B–F implementation 23–36 days; A–F 25–39. Allow ~20% contingency (about 30–47 days) for policy/data/concurrency findings. | 25–39 + contingency |

Accounting approvals and exact historical reconciliation are on the critical path. Master registration must not be held up by unapproved installment policy, but finance cannot be marked complete while its own mappings are unresolved. No UI stage publishes a button whose posting contract is absent.

## 9. Verification plan and dependencies

Use existing Python unittest, guarded PostgreSQL 17 runners and frontend Vitest/TypeScript/ESLint/build tooling; no new dependency assumed. Before implementation freeze exact safe commands in the stage plan using the existing offline environment guards (no `.env`/live connections) and current frontend test configuration. Do not run external AI smoke scripts. Retain all existing CI jobs and add AP-specific invariants rather than replacing historical coverage. Require exact command, exit code, counts, safe excerpts and commit/run identity for each PASS.

Dependencies on later work: customer accounts reuse the financial primitives through separately reviewed AR adapters; payment-management revision adds approved provider intent/settlement evidence, account transfers/bank matching; costing revision supplies cost events/valuation/COGS and return variances; accounting/expense revision completes global GL/period/expense/P&L coverage; reporting revision adds global financial reporting; storage/custom fields, installments/revolving agreements and procurement expansion have independent decisions. No invented future revision numbers or automatic implementation authorization.

| Rule family | Proposed control / acceptance |
|---|---|
| TEN-01–07 / AUTH-01–03 | Existing identity/context + named finance permission/epoch guards; scoped FK/RLS/cache; AC03/08/09/16. Platform and sensitive approvals remain explicit. |
| MON-01–06 / INV-01–05 / TXN-01–04 | Decimal snapshots, balanced journal/source uniqueness, stock authority, caps, atomic caller-owned posting and durable retry; AC05–14. |
| PAY-01–03 / AUD-01–03 | No card credentials; recorded versus external settlement; append-only audit/history, timezone/date snapshots. External integration deferred rather than simulated. |
| SEC-01–05 / DEP-01–03 / DB-01 | Strict bounded contracts, PII minimization, no new dependencies, additive RLS migrations and verified recovery; AC01/03/16. |
| TST-01–05 / REV-01–03 / WF / DOC | Exact evidence, performance budgets, independent review, approved stage scope; only owner declares completion. |
| OFF / AI / FISC | No offline posting, AI posting or new fiscal behavior; legal/tax acceptance not inferred from optional tax identifiers. |

## 10. Planning verification and handover

- Completed: relevant repository/spec/reference inspection, source-level current-state audit, private visual workflow review, local REV-003 evidence metadata review and this proposed architecture/plan.
- Current task changes: **this document only**. Existing requirements and untracked review artifacts preserved.
- Runtime/backend/frontend/PostgreSQL tests: **NOT RUN for this documentation-only task**. Owner-reported CI and historical artifact results are attributed above; none proves REV-005 behavior.
- Documentation checks: link/path targets and whitespace to be checked before handover; no application edits, migrations, installs or commits.
- Remaining implementation blockers: owner approval of this FULL plan; accountant/owner financial decisions; accepted baseline/independent-review evidence; stage-specific schema and PostgreSQL verification. No production-readiness or REV-003/REV-005 completion claim.

## B.3.8.3?5 coordinated completion ? 19 December 2026

Owner explicitly authorized this bounded batch: backend concurrency/overflow
verification, permission-aware reactivation UI and the two specified UI fixes.
Reuse current supplier confirmation, session generation, permission cache and
versioned API patterns. One shared action in directory/profile; explicit confirm,
single dispatch, refresh required on conflict/unknown outcome, no automatic write
retry. Preserve code/category and invalidate supplier directory/profile queries.
No finance, migrations, dependencies or unrelated refactoring. PostgreSQL tests
are prepared only; committed synthetic fixtures require separate explicit approval.
Acceptance: one successful competing transition plus one 409, unchanged counter,
overflow rollback, permission/session retirement, errors 403/404/409 and ambiguous
responses; initial category loading has no premature recovery warning; one CSS
required marker. Regression: M1, foundation, full Vitest, TypeScript, whitespace.
Budget: no additional background API calls; one PATCH per confirmed mutation,
existing supplier cache refresh and one explicit recovery GET when needed. Live
PostgreSQL latency/concurrency evidence remains pending, not inferred from SQLite.
Previously reported 376 backend/423 frontend and 23 PostgreSQL checks are owner
evidence preceding this batch. Status IN_PROGRESS; owner alone marks complete.

### B.3.8.3?5 execution evidence ? 19 December 2026

Status REVIEW; owner completion pending. Implemented the shared directory/profile
reactivation controller and exact HTTP 200/identity/code/category/version response
validation. Confirmed writes refresh supplier caches; stale session/permission
callbacks retire; uncertain/403/404/409 outcomes require reload. UI marker and
initial category recovery-message defects corrected without removing recovery.

Exact commands: root `.\.venv\Scripts\python.exe -m unittest discover -s tests/m1 -p "test_*.py" -q`
374 passed (15.854s); foundation equivalent with `-s tests/foundation` 4 passed
(0.023s). Frontend `node node_modules/vitest/vitest.mjs run --reporter=dot`: 453
passed, 35 files (28.46s); final controller adjustment verified with the two new
reactivation test files, 28 passed (5.33s). TypeScript `--noEmit --incremental false`,
new reactivation files ESLint, runner py_compile and git diff --check passed; all
exit 0. Original existing count was 369 M1 tests; five added tests give 374. Owner's
earlier 376 figure is historical, not silently represented as reproduced.

Broader changed-file lint remains FAIL: four pre-existing React refs/effect errors
in supplier profile/form/directory and three API unused-variable warnings. The one
new controller lint error was fixed; no suppressions or unrelated lifecycle refactor.

Prepared `tests/m1/run_local_supplier_reactivation_concurrency.py`: guarded local
HTTP race expects [200,409], one version increment, unchanged counter/code/category;
then transaction-local overflow/injected-failure rollback checks. Creates no records.
Requires explicit approval of an existing synthetic supplier transition and active
actor/session; winner commits, no silent reversal. NOT RUN. Offline runner safety
tests reject missing approval/environment before network access. No database access
or migrations performed. Live latency/SQL/checkouts and independent review/browser
acceptance remain pending. No added background requests; existing budget tests pass.
Detailed report: Desktop/REV-005/2026-12-19-B3-8-3-5-execution.md.

### Verification closure correction - 19 December 2026

Owner authorized bounded verification/lint fixes. All supplier-folder ESLint errors
and warnings now resolved (four reported errors, three warnings, plus one confirmed
category page-clamping effect error). No suppressions or unrelated refactoring.
Historical count verified from owner report: 372 M1 + 4 foundation = 376. Previous
369+5 explanation was wrong: three appended service tests were below __main__ and
not discovered. Moved them into the class; now 378 M1 (19.473s), 4 foundation
(0.022s), 453 Vitest (35 files, 33.53s), TypeScript, supplier-folder lint and whitespace
all pass, exit 0. Three service tests and three runner guard tests add six to 372.

Added --rollback-only to local runner, with explicit rollback and bounded waits.
Supplied environment is guarded Supabase, incompatible with loopback-only runner.
m0_test_guard configuration checks pass offline; no database connection or writes.
Owner explicitly instructed to report incompatibility rather than bypass guards.
Supabase-compatible rollback execution and approved committed concurrency remain
BLOCKED/pending. Focused self-review found no additional confirmed production
reactivation defects; it is not independent review or PostgreSQL execution evidence.
Report/checklist: Desktop/REV-005/2026-12-19-supplier-verification-final.md.
Status REVIEW; no claim of completion or production readiness.
