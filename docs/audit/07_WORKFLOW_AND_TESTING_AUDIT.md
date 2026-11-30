# Workflow, testing and operational readiness audit

Audit date: 2026-11-26. Local source traces only. A complete source path is not evidence of production success. No service was started and no HTTP, database, migration or external-service call was made. App modules were not imported by verification.

## Common boundaries

All protected routes invoke get_current_user (app/auth/dependencies.py:13), which verifies token with Supabase, retrieves a local profile, checks active status and active business for ordinary users. Platform business administration adds require_platform_admin. Other operations do not invoke granular require_permission. Each service opens/closes a SessionLocal; checkout, receipts and returns create related records within a single commit. A post-commit refresh/read failure cannot be undone by rollback. This matters for retries.

## W01 - Business creation and user authentication

Frontend: frontend/app/(app)/admin/businesses/page.tsx:46 -> POST /businesses (app/routes/businesses.py:21) -> BusinessCreate name validation (app/schemas/business.py:8) -> platform admin guard -> business_service.create_business (:26) -> insert Business and commit (:35) -> ORM response/list refresh. Bad name fails before service; DB integrity error rolls back. There is no initial owner/default-role/permission provisioning; successful business creation does not imply usable onboarding.

User creation: frontend/app/(app)/settings/users/page.tsx:130 -> POST /users (app/routes/users.py:16) -> UserCreate email/name/password/UUID schema (:6) -> authentication only -> user_service.create_user (:27) resolves target business, validates same-business role -> Supabase admin.create_user (:67) -> Profile insert/commit (:88) -> user_response. Provider success followed by DB failure leaves possible orphan auth user. The role dropdown is empty for an unseeded tenant; POST /roles is backend-only.

Login: frontend/app/login/page.tsx:32 -> POST /login (:28 routes/users) -> UserLogin schema -> Supabase sign_in_with_password (user_service.py:131) -> access/refresh HttpOnly cookies -> GET /me -> authenticated layout. Supabase and local profile status are checked at /me/protected operation, not as part of a coordinated onboarding transaction. No refresh consumer; logout removes cookies only. Verify disabled users/businesses, invalid tokens, role bootstrap, expiry and provider/DB failure recovery.

## W02 - Product creation and opening stock

Frontend: products/page.tsx:62 and product-form-dialog.tsx -> POST /products (routes/products.py:29) -> ProductCreate (schemas/product.py:8) -> auth only -> product_service.create_product (:44), same-tenant Category check -> insert Product with cost/sell/tax/threshold -> commit (:76) -> returned product and query invalidation. Category creation is separate; archive is a status update, retaining IDs.

Opening stock is a separate operation: inventory/page.tsx:47 -> POST /inventory/opening-stock (routes/inventory.py:21) -> OpeningStockCreate positive Decimal (:8) -> inventory_service.create_opening_stock (:13), tenant product check (no archive rejection in this opening path) -> positive opening movement with created_by -> commit (:49) -> movement response. Product creation does not atomically create opening stock. Failure in the second step leaves a valid zero-stock product, not a partial completed sale. Repeated opening submissions are allowed; no opening uniqueness/replay guard. Verify precision, duplicate retry, tenant category/product swap and archive behavior.

## W03 - Supplier creation and stock receiving

Supplier screen suppliers/page.tsx:44 -> POST /suppliers (routes/suppliers.py:20) -> SupplierCreate trims required contact fields/notes (schemas/supplier.py:31) -> auth only -> supplier_service.create_supplier (:22) -> Supplier insert/commit (:37) -> ORM response. Required email/address/contact can be operationally restrictive; email is a plain string here, unlike Customer EmailStr.

Receipt screen inventory/receipts/page.tsx:48 -> POST /inventory/receipts (routes/inventory.py:43) -> StockReceiptCreate and item schema (schemas/stock_receipt.py:8), positive quantities/nonnegative costs, duplicate product rejection -> auth only -> stock_receipt_service.create_stock_receipt (:37), active tenant supplier and tenant/non-archived products -> Decimal unit/line/total costs -> StockReceipt header flush -> item flush -> matching received InventoryMovement with receipt/item FKs -> one commit (:147) -> get_stock_receipt via separate session -> StockReceiptDetail response.

All document/stock inserts before commit roll back together. Response read failure after commit does not undo stock. No supplier payable/payment, invoice duplicate check, purchase approval or cost-method update occurs. Generic POST /inventory/receive remains a separate overlapping path without supplier/cost/date document linkage (inventory_service.py:66). Verify fault injection before commit, lost response/retry, duplicate products and foreign supplier/product IDs.

## W04 - Stock adjustments

inventory/page.tsx:47 -> POST /inventory/adjust (routes/inventory.py:100) -> StockAdjustmentCreate (schemas/inventory.py:22), positive quantity, allowed adjustment types and mandatory damaged/lost notes -> auth only -> inventory_service.adjust_stock (:209), tenant product/archive check -> sum current stock for decreases -> reject if negative -> signed InventoryMovement with actor/reference/reason -> commit (:265) -> movement response and cache invalidation.

Sequential behavior guards negative stock; read/check/insert is not serialized with other decrements. Concurrent adjustments can violate balance despite individual successful responses. Adjustment/out/damaged/lost all need a common lock protocol. There is no physical count document, expected-count snapshot, independent verification, approval or quarantine balance. Verify synchronized PostgreSQL sessions and cancellation/retry behavior.

## W05 - POS checkout

pos/page.tsx:35 -> product-picker/cart-panel -> pos/_lib/pos-api.ts -> POST /checkout (routes/orders.py:13) -> CheckoutRequest (schemas/order.py:19), nonempty items, positive quantities, nonnegative discount and method enum -> auth only -> order_service.checkout (:198).

Service: validates same-tenant unarchived customer; combines repeated product lines; sorts product IDs; locks each product (:241-257); checks current ledger quantity; takes selling price and tax from product, never from client; rounds monetary values; rejects discount greater than subtotal; allocates discount proportionally and reconciles rounding remainder; computes tax and total. Then creates completed Order, flushes ID, creates Invoice under business lock and tenant-number uniqueness, OrderItems, full-amount Payment, and negative SALE InventoryMovements; commits once (:476); refreshes and returns IDs/number/totals/payment/items.

Before-commit errors roll back all local writes. Client previews use Number and do not duplicate backend rounding exactly (pos/page.tsx:69). After-commit response failure permits retry duplicate (S04). Concurrent checkout lock ordering is good; adjustment writer bypasses it (S03). No credit balance, split tender, gateway settlement, held sale or offline persistence. Verify duplicate lines, last-unit concurrency, discount rounding, fractional quantity, archived/foreign products/customer, all-or-nothing rollback and response-loss retries.

## W06 - Payment recording

Cart method/reference (pos/_components/cart-panel.tsx:169) -> CheckoutRequest -> checkout transaction -> Payment amount=total_amount/status=completed (order_service.py:446) -> row shares order/business IDs -> payment summary returned with sale. DB: models/payment.py:13. There is no standalone payment route, captured tender amount/change calculation, actual payer/recipient, independent recorder or effective payment date. Actor is inferred from Order.created_by.

This records the operator's assertion of a completed payment. It is not proof of bank/card settlement. One payment is created by current checkout; schema permits multiple rows per order, but detail/listing queries assume a single payment or join without pre-aggregation. Refund is a separate return-linked event. Verify full amount/method/reference and response-loss duplicate behavior; do not add split payments without changing downstream contracts.

## W07 - Invoice generation, viewing and PDF

Checkout creates Invoice before its single commit (order_service.py:408). generate_invoice_number (:28) locks Business, finds lexicographically latest number under prefix, parses/increments suffix, formats six digits. Invoice has unique order_id and business+number constraints (models/invoice.py:13). No independently editable invoice API.

invoices/page.tsx:112 -> GET /invoices (routes/invoices.py:13), search and dates -> invoice_service.get_invoices (:42), tenant-filtered joins -> listing. invoices/[invoice_id]/page.tsx:115 -> GET detail -> tenant invoice/order/current business/current customer/current product lookup -> monetary snapshot plus live identity fields. Print calls window.print (:244), with print CSS; PDF download -> GET /invoices/{id}/pdf (:39 routes) -> generate_invoice_pdf (:299) -> ReportLab bytes/content-disposition.

No DB writes during rendering. Missing linked data can produce 404; PDF generation/response can fail without affecting posted sale. Live identity/currency creates historical changes (S05); numbering crosses a lexicographic boundary at seven digits (S13). Verify repeated renders after master changes, page overflow/long names, branding/logo differences between browser/PDF, filename handling and numeric rollover. No PDF was generated from live data.

## W08 - Full and partial returns

returns/page.tsx:60 -> selects completed order/details and previously returned quantities (fetches each relevant return) -> return-create-panel -> POST /returns (routes/returns.py:13) -> ReturnRequest schema -> auth only -> return_service.create_return (:273). It locks tenant Order, requires completed status, rejects duplicate item IDs, locks selected OrderItems and verifies membership. Prior completed return quantities/discount/tax/line totals are aggregated. Requested quantity cannot exceed remaining.

calculate_return_amounts (:228) proportionally allocates amounts and uses the remaining monetary residue when final remaining quantity is returned. Return header/items created; restock=true adds positive return movements; restock=false adds none; one automatic Refund created; single commit -> refreshed detail response. Entire local posting is atomic before commit. Order remains completed; reports separately subtract refunds, rather than modifying original sale. No direct/unreferenced return, per-item disposition, stock-only return or purchase return.

Verify full return, multiple partial returns totaling original quantity, rounding residue, foreign order/item IDs, repeated request and concurrent returns. UI prior-return data can be stale, so backend cap/lock is the authority. It prevents over-return, not replay deduplication.

## W09 - Refund processing

Refund method/reference from return-create-panel.tsx:211 -> ReturnRequest -> return_service.create_return (:273) -> amount derived from original sale snapshots, not freely entered -> Refund references Return/Order/Business with unique return_id (models/refund.py:29) -> same return transaction -> response/history/customer profile.

No external money transfer is executed; completed means recorded refund, not confirmed bank movement. Return always generates refund; stock-only and account-credit alternatives are unavailable. No independent approval, payer/payee, reversal or settlement. Missing refund causes return-detail 404 (return_service.py:178). Verify exactly one refund per return and monetary/quantity conservation; partial response failure can lead to repeated partial return/refund.

## W10 - Customer purchase history

customers/page.tsx -> customers/[customer_id]/page.tsx:55 -> GET /customers/{id}/profile (routes/customers.py:46) -> auth only -> customer_service.get_customer_profile (:97), tenant customer validation -> completed Order aggregates for total count/spend/max date -> tenant-filtered order/payment/invoice and return/refund queries -> dictionary response.

Read-only. Totals are transaction-derived, not manually stored; total_spend is gross completed-order total, with returns shown separately, not an AR balance or net-spend ledger. Multiple payments would duplicate history join rows unless aggregated first. Verify walk-in exclusion, archived customer visibility, refunded-order semantics and future split-payment cardinality.

## W11 - Inventory valuation

reports/page.tsx -> inventory-section.tsx:35 -> GET /reports/inventory (routes/reports.py:88) -> auth only -> report_service.get_inventory_report (:541) -> tenant movement SUM per product -> left join to active/non-archived products, stock x current Product.cost_price -> totals/current inventory/history (latest 100 rows) -> tables.

No inventory balance writes and no valuation layers. Receipt unit costs are historical data but not the value source. Archived products with nonzero stock disappear from valuation. No historical-as-of valuation, weighted-average, FIFO, COGS or gross profit. Verify zero-stock products, negative-balance anomaly visibility, archived stock, changed product cost and receipt-cost differences.

## W12 - Dashboard and report calculations

dashboard/page.tsx:39 / reports/page.tsx:75 -> /reports/dashboard, /sales, /products, /customers, /returns, /inventory -> ReportRange enum (schemas/report.py:4), custom dates validated by resolve_date_range (report_service.py:30) -> auth only -> tenant-filtered aggregations -> response -> shared KPI/report tables.

Today/yesterday/this week/month/year/custom plus last 7 days use UTC. End boundary is next-day exclusive; weekly start Monday. Dashboard: completed-order total/count; completed-refund sum by refund date; net_sales=sales-refunds; products_sold=sum sold item quantities without subtracting returned quantities; AOV=gross completed sales/count; low-stock count is current, not historical. Sales reports group orders and payments; products report ranks gross sold quantities/revenue; customers report ranks named customers; returns report totals refunds/return reasons. Inventory ignores date range and reflects current state.

A refund of an older sale can legitimately make today's net-sales metric negative; metric labels should explain basis. Separate SQL queries do not establish a single reporting snapshot under all isolation levels. Currency/timezone and future multiple-payment semantics need verification. Verify boundary dates, empty datasets, zero totals, late returns, archived products, gross vs net interpretations and query latency.

## Existing tests and safe verification results

| Check | Result | Meaning / limitation |
|---|---|---|
| Python ast.parse of app/**/*.py, migrations/**/*.py and test_llm.py | TEST_PASSED: 89 files | Syntax only; read source without importing modules or writing bytecode. No behavior, dependency compatibility or SQL checked. |
| node node_modules/eslint/bin/eslint.js . in frontend | TEST_PASSED, exit 0: 0 errors, 17 warnings | Existing installed ESLint/config; no --fix/cache. Warnings include unused vars, unstable useMemo dependencies and invoice img guidance. |
| node node_modules/typescript/bin/tsc --noEmit --incremental false in frontend | TEST_PASSED, exit 0 | No emitted code/build cache. Uses current installed types/generated type environment; not a clean build or UI test. |
| Runtime unit/integration/end-to-end tests | NOT_TESTED | No existing business test suite or isolated DB/auth fixture identified. |
| test_llm.py | NOT_TESTED deliberately | Imports dotenv and executes external OpenAI request at top level (line 10); unsafe for this audit scope. |
| evals/business_insights/cases.json | STATIC_REVIEW | Four declarative AI examples, no runner/assertion integration; no operational POS coverage. |
| Migrations, DB constraints, RLS, concurrent transactions | NOT_TESTED | No approved isolated database available; migration execution forbidden. |
| Browser rendering / print / scanner / Balansa comparison | NOT_TESTED | No local runtime launched and no reference screenshots found. |
| Production build | NOT_TESTED | Build can write artifacts and next/font/google may fetch assets; unnecessary for authorized audit-only checks. |

No unit, integration, authentication, tenant-isolation, permission, inventory, checkout, payment/refund, migration or E2E business test files were identified in non-generated source. No pytest configuration/fixtures or frontend test runner script found. Dependencies do not include a declared pytest suite. Tests were not invented or installed.

## Required isolated acceptance cases

| Area | Required proof |
|---|---|
| Tenant/session | Two tenants, all ID swaps, nested item swaps, platform vs ordinary user, same-browser cache switch, in-flight stale response after logout |
| Permissions | Owner/manager/cashier/inventory-manager operation matrix, direct API calls, user/role/settings restrictions |
| Inventory | Ledger sum equals source events; zero/negative/fractional/max quantity; checkout-vs-checkout, adjustment-vs-adjustment, checkout-vs-adjustment |
| Receiving | Header/items/movements rollback; duplicate request/product/reference; archived/foreign supplier/product; actor/source FK consistency |
| Sales/payment | Trusted prices/tax, discount rounding, all-or-nothing writes, lost-response retry, duplicate product lines, deterministic numbering |
| Invoices | Snapshot invariance, prefix/rollover, no unintended modification, long/multipage PDF and print output |
| Returns/refunds | Full/partial/repeated/concurrent return, final rounding residue, correct restock flag, original price after price change |
| Customers/reports | Gross/net meaning, date/timezone boundaries, late refunds, empty data, current vs historical inventory, multiple-payment joins |
| Migrations | Fresh isolated PostgreSQL schema; upgrade from previous revisions with synthetic transactions; constraint backfills; restore rehearsal |
| Operations | Startup configuration failure, provider timeout, pool exhaustion, log redaction, backup restore and recovery-time evidence |
| Performance/UX | 3,000+ products, long movement/order history, scanner/keyboard, focus trap, small screens, cashier network interruption |

## Operational readiness

No CI workflow, Docker/container configuration, deployment manifests or repository-specific hosting pipeline found. frontend/package.json supplies dev/build/start/lint; README only covers local venv/install/uvicorn. frontend/next.config.ts:3 sets Turbopack root. No approved production topology can be inferred.

Required variable names from source: DATABASE_URL (SQLAlchemy/Alembic), SUPABASE_URL and SUPABASE_KEY (auth), FRONTEND_URL (CORS), ENVIRONMENT (cookie policy), NEXT_PUBLIC_API_URL (browser endpoint). OPENAI_API_KEY belongs to untracked experiment only. Values were not inspected. connection.py:23 requires SSL mode and uses pool_pre_ping; actual TLS trust/DB role/pooler settings are unverified.

No backup/restore runbook, scheduled backup evidence, alerting integration, structured request IDs, error reporting service, deployment smoke script or health/readiness implementation was found. Provider-managed controls may exist outside repository. README /health and actual GET / mismatch should be corrected only in a separately authorized implementation task.

Commercial release needs evidence of enforced tenant/permission boundaries, reliable posting/recovery, cash/refund accountability, isolated acceptance tests, validated migrations and restore rehearsal. This report does not certify production readiness.

Additional PDF verification: S16 identifies unescaped customer Paragraph content. An isolated renderer test must prove text is treated literally and cannot invoke image/file/network resolution. Generic opening/receive also allow archived products; verify consistent archive policy.
