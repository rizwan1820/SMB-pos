# Implementation readiness advisory

Audit date: 2026-11-26. This is an advisory dependency sequence, **not an approved development plan**. No implementation is authorized by recommendations below. The existing codebase should be retained and improved.

## Retain with targeted verification

| Foundation | Evidence | Why retain / conditions |
|---|---|---|
| FastAPI router/service separation and SQLAlchemy models | app/main.py:20; app/services/order_service.py:198 | Clear module boundaries; introduce common posting/authorization conventions without wholesale replacement. |
| Tenant context and related-master checks | app/auth/dependencies.py:13; app/services/product_service.py:44 | Current profile-derived business and same-tenant checks are reusable; add tests/DB defense. |
| Platform admin boundary | app/auth/dependencies.py:80; app/routes/businesses.py:16 | Explicit separate privilege exists; improve onboarding and bootstrap. |
| Product/category/supplier/customer masters and archive APIs | app/services/product_service.py:150; app/services/customer_service.py:291 | Preserve IDs, historical references and working CRUD screens. |
| Signed inventory movement ledger | app/models/inventory_movement.py:13 | Derivable stock is a sound base; strengthen source links, precision and writer locks. |
| Atomic checkout with trusted prices | app/services/order_service.py:198 | Server-controlled prices, Decimal rounding, sorted product locks and one commit are valuable. |
| Invoice numbers and monetary item snapshots | app/models/invoice.py:13; app/models/order_item.py:41 | Preserve existing numbers/amounts; add immutable presentation snapshots. |
| Linked returns/refunds | app/services/return_service.py:273 | Preserve cumulative quantity checks, locks, final rounding residue and restock decision. |
| Supplier receipt header/items/source FKs | app/services/stock_receipt_service.py:37 | Extend into purchasing documents rather than replacing stock provenance. |
| Customer transaction-derived history and basic reports | app/services/customer_service.py:97; app/services/report_service.py:140 | Keep operational reporting while clarifying semantics and currency/timezone. |
| Domain screens and reusable UI primitives | frontend/components/ui/button.tsx:1; frontend/app/(app)/products/page.tsx:39 | Retain useful forms/tables; incrementally align navigation with approved Balansa references. |
| Alembic history and UUID keys | migrations/env.py:34; app/models/__init__.py:5 | Extend with additive migrations; do not reset history or regenerate production IDs. |

RETAIN does not mean safe to deploy unchanged. Cross-cutting S01-S08 must be resolved/verified first. The safest immediate retention decision is to preserve these modules and data structures, not replace them.

## Improve before broad feature expansion

1. **Session and permissions:** eliminate cross-tenant cache carryover; define tenant/user query identity; handle logout/refresh; wire granular operation checks; provision initial roles/owner. S01/S02/S07/S10.
2. **Posting invariants:** common lock order for every stock decrement; tenant-scoped idempotency keys and durable result retrieval; explicit precision before arithmetic/persistence; invariant constraints and reliable error contracts. S03/S04/S06.
3. **Historical documents:** snapshot party/item identity, currency and relevant tax/business fields; define immutable posting and explicit corrections. Preserve existing monetary snapshots. S05.
4. **Tenant database controls:** audit actual Supabase exposure/roles/RLS in isolated configuration; add tenant relationship constraints where appropriate; test every cross-tenant ID path. S08.
5. **Operational correctness:** business timezone/PKR formatting, active-vs-archived valuation, actor visibility, typed movement links, numbering counter, pagination/search and scanner flow. S09/S11/S12/S13/S15.
6. **Assurance:** isolated PostgreSQL/auth fixtures, permission/isolation/concurrency suites, CI, migration rehearsal, backup restore and observability. S14.

## Missing domain capabilities

- Product hierarchy, brand/manufacturer, variants/custom fields, UOM/conversions, price lists/wholesale/customer quantity tiers, barcode generation/scanning, imports/exports, bulk pricing preview/history.
- Physical stock count/variance verification, quarantine/disposition stock, reorder recommendations, warehouses/transfers, batch/serial/expiry, cost layers and COGS.
- Purchase orders, supplier invoices, invoice verification, partial-receipt tracking, purchase returns/credits, supplier attachments, approvals, purchasing tax/discount/payment workflow.
- AP and AR subledgers, opening balances, credit limits/agreements, dues/schedules, allocations, advances, subsequent payments, statements, aging and reconciliation.
- Split tender/credit checkout, held/resumed/awaiting sales, quotations/sales-order lifecycle, project/site references and advanced invoice filters.
- Direct stock returns, stock-only returns, per-item disposition, account credits and controlled reversals.
- Cash/bank accounts, register shifts, cash expected/actual counts, deposits/withdrawals, expenses, vouchers, balanced journal, financial periods and financial statements.
- Full employee/change audit trails, approval rules, notifications/outbox/retry/delivery logs, authorized recipients, WhatsApp/email integration, favorite/exported reports and commercial operations controls.

These gaps are expansion proposals except the narrower original requirements already marked PARTIAL/NOT_FOUND in document 02. FBR remains a future-phase integration decision.

## Suggested dependency sequence and review gates

| Sequence | Advisory scope | Dependency / evidence before proceeding |
|---|---|---|
| 1 | Establish reproducible isolated dev/test baseline and approved permission matrix | Snapshot source state; no production migration. Confirm versions/auth fixture and synthetic data strategy. |
| 2 | Tenant session/permission/onboarding controls | S01/S02/S07/S08/S10 tests pass for two tenants and all roles. |
| 3 | Financial/inventory posting reliability | Concurrent decrements nonnegative; source/document conservation; durable replay behavior; precision tests. |
| 4 | Historical snapshots and document lifecycle | Legacy truth preserved; corrections/reversals specified; printed output invariant under master edits. |
| 5 | Product/UOM/pricing foundation plus scanner/volume usability | Owner approves selling/purchasing units, conversions, discounts, tax and wholesale tiers. |
| 6 | Purchasing document chain and supplier subledger | Separate receipt from invoice; liabilities/payment allocations reconcile; both supplied credit scenarios proven. |
| 7 | Customer subledger and credit POS | Full/partial/split/advance collection uses same allocation/reversal concepts; AR aging/statements reconcile. |
| 8 | Cash shifts, expenses and accounting foundation | Accounts/posting rules/fiscal periods approved; journal balances and subledgers reconcile to control accounts. |
| 9 | Stock count/disposition, warehouses and advanced inventory where needed | Reliable ledger/UOM/costing exists; approved physical operations and tracking needs. |
| 10 | Reporting/notifications/commercial operation hardening | Underlying metrics/ledgers correct; recipient authorization/outbox retries; backup restore and monitoring evidence. |
| 11 | Optional integrations including FBR | Separate scope, official requirements validation and owner approval; no tax compliance inferred from current schema. |

This sequence is not a time estimate or fixed release commitment. Some product/UX research and isolated operational setup can proceed alongside earlier design decisions, but accounting/credit code should not bypass posting invariants.

## Proposed financial architecture boundaries

Keep sale orders/invoices, receipts and returns as operational documents. Introduce explicit supplier invoices and customer receivables rather than overloading receipt/order totals with mutable balances. A payment has its own identity, business, direction, effective timestamp, method/account, actual parties, recorder, reference and notes. Allocation rows link portions to one or more open documents; unallocated amount is explicit. Credits/advances and reversals require their own auditable postings.

Customer/supplier outstanding should reconcile from posted obligations minus allocated credits/payments, with opening balances entered through approved opening documents. Do not maintain an independently editable balance without reconciliation. Invoice status must derive consistently from allocations, due dates and reversals. Recurring schedules describe promises and do not themselves reduce payable.

If full accounting is chosen, design balanced journal entries/lines with source-document linkage, posting uniqueness, account/currency policy, fiscal period and reversal references. Operational payment/refund rows alone cannot produce reliable P&L or balance sheet. Inventory costing and COGS need historic cost data; gross sales minus current master cost is not historical profit.

## Migration and data-preservation considerations

- Preserve UUIDs, invoice numbers, item monetary snapshots, movement quantities, source references, receipt costs, actors and timestamps.
- Use expand/backfill/validate/contract migrations with a reviewed rollback/restore plan. Do not casually run destructive downgrade functions.
- Profile invalid tenant relationships, nulls, unknown status strings, duplicate SKU/barcodes and precision overflow before adding constraints. Decide how archived duplicate catalog identifiers are handled.
- Convert text movement references only when the referenced document is unambiguous and same-tenant. Keep original reference and record unresolved legacy links.
- Add frozen document values prospectively. Historical snapshots may be partially reconstructible; label reconstructed/unknown evidence honestly, never substitute current identity as certified historic truth.
- Do not derive opening AP from receipts alone: receipts may have been paid, disputed or missing supplier invoices. Reconcile owner-approved invoices/payments and opening balances. Apply the same discipline to customer credit.
- Preserve original full-paid checkout assumptions while introducing allocations: reconcile existing payment rows to sales, and migrate readers before allowing multiple payments.
- Backfill stock valuation only from defensible cost evidence; existing movement ledger has quantities, not complete FIFO layers. Owner must approve opening valuation date/method.
- Rehearse on isolated copies or synthetic data under proper authorization; verify row counts, tenant ownership, stock sums, sale/refund totals, number uniqueness and restore usability.
- Avoid a full rewrite unless later evidence shows a specific unfixable boundary. No such necessity was established here.

## Decisions for the business owner

These are requirements questions for the next design phase, not blockers to this audit:

1. Role/permission matrix: who may price, discount, receive, adjust, refund, create employees, change settings, override credit and approve corrections?
2. Product identity: required brands/subcategories/variants, SKU/barcode uniqueness, purchase/sales units (piece, box, meter, liter), fractional precision and conversion rounding.
3. Pricing/tax: retail vs wholesale/customer tiers, inclusive/exclusive taxes, discount limits, effective price dates and historical snapshots.
4. Supplier credit: limit basis, upfront enforcement/override, invoice allocation priority, installment start/day, additional-purchase policy, advances, disputes and overdue consequences.
5. Customer credit: limits, due-date terms, walk-in credit policy, project/site attribution, deposits, collection allocation and reminder consent.
6. Receiving/counting: separate receiver/operator/verifier, discrepancy tolerance, approval rules and stock disposition categories.
7. Returns/refunds: referenced vs unreferenced, proof requirements, per-item restock/disposition, stock-only return, account credit, refund approval and method.
8. Cash accountability: register/shift ownership, opening float, close counts, shortages/excess, cash/bank accounts and reconciliation responsibilities.
9. Accounting: operational subledgers first or full double entry; costing method, fiscal year, periods, opening balances, accountant review and currency policy.
10. UI: provide representative Balansa references and cashier workflows; confirm target desktop/resolution/scanner/printer setup. Direct visual comparison was unavailable.
11. Operations: hosting/topology, backup retention, acceptable recovery objectives, monitoring recipients, deployment responsibility and supported offline behavior.
12. Notifications/integrations: approved recipients/channels, privacy/consent, delivery timing, export needs and separately scoped FBR phase.

## Candidates for consolidation or deferral

REFACTOR candidates: repeated fetch/error/currency helpers, repeated money rounding utilities, inconsistent manual fetch vs query caching, shared transaction/authorization boilerplate. Preserve domain behavior and test before consolidating.

VERIFY candidates: generic receive vs supplier receipt overlap; API-only role creation; product-supplier association UI; /health documentation mismatch. None should be removed automatically.

DEFER: untracked AI schemas/evals and FBR integration until their scope/prerequisites are approved. Existing AI files are preserved user work. There is no evidence-based requirement to remove any module during this audit.

## Readiness conclusion

Source foundations support incremental improvement. Original Phase 1 operational acceptance is still unproven and has material gaps. Expanded supplier/customer credit and accounting require new domain records and invariants; they are not switches that can safely be enabled on current completed-payment fields. Use the audit evidence to prepare revised requirements and a separately approved implementation plan.
