DOCUMENT 03 / VERSION 2.3 / 29 NOVEMBER 2026

SMB POS & ERP Platform • Draft for owner approval

## Purpose

Consolidate the original lean commercial MVP and the expanded retail/wholesale ERP direction into one controlled product baseline. Commercial product for similar retail, wholesale and distribution businesses from the outset. Haji Deen Muhammad & Sons, Lahore, Pakistan, is the first deployment and reference only. Retain the existing application and extend it incrementally.

## Authority and status

This draft does not authorize implementation. Original Phase 1 commitments remain historical baseline requirements. Previously discussed business needs are carried forward; proposed capabilities and priorities require owner approval. Documents 04A–04J provide functional detail; Documents 05–06 will define architecture and release gates.

## Canonical format and decision provenance

Markdown is the canonical editable format by owner authorization on 2026-11-29 (Controlled Documentation Corrections D01-D05). This v2.3 file is the only active Master baseline. The existing v2.2 DOCX is a historical artifact, not a competing active baseline; it has not been updated or verified for parity. Original v2.2 Markdown bytes are preserved outside active documentation at `.local-only/pos-references/documentation-baseline/docs/requirements/Document_03_Master_Product_Requirements_v2.2.md`; the former active filename is a historical locator only. No Git version of the original was available at task start (untracked).

The owner confirmed one operational branch per business with multiple individually authorized employees on 28 November 2026, as recorded in 04A.12, and explicitly authorized recording that direction in this correction request on 29 November. Future branch readiness remains; additional operational branches require separately approved scope. Acceptance of the engineering workflow and these limited documentation corrections does not approve this entire Master, module drafts, implementation, financial policies or D06-D12 decisions.

## Priority convention

F = foundation or Phase 1 acceptance; C = proposed core operational release; E = proposed expansion; L = later / separately approved. These are planning classifications, not committed dates. Audit status is static evidence, not acceptance.

## Source register

- S1 - [Original Phase 1 SOW](../../POS_Inventory_MVP_Requirements_Scope_of_Work.pdf) (historical baseline).

- S2 - POS_Improvement_Requirements_v1.docx (historical source; not present under this name; no fabricated replacement).

- S3 - Document_01A_POS_Reference.md (historical source not present under this name). Current [module reference indexes](../references/README.md) distinguish private source images from published sanitized evidence; hidden behavior remains unverified.

- S4 - POS audit.zip (historical archive name not present); available [executive summary](../audit/01_EXECUTIVE_SUMMARY.md) and [feature matrix](../audit/08_FEATURE_MATRIX.csv), 26 Nov 2026, baseline 198a84635ce378bb89b25e4281ea0586732253a3.

- S5 — Prior business discussions and capability blueprint (conversation context; not a separately verified source file).

- S6 — Engineering workflow v2.0 and Codex verification reports, 27 Nov 2026 (reported local inspection, not runtime verification).

## Change control

Revision 2.1 — 27 Nov 2026: owner-requested commercial configurability, consistent business currency and multi-invoice customer returns (MPR-01, 02, 11, 18, 19). Existing audit baseline and other requirements retained. Revision 2.2 — 28 Nov 2026: incorporate subscription entitlements and custom roles agreed in principle in 04A; register 04A–04J. Affected MPR-02, 04, 17, 19, 20; audit unchanged.

Revision 2.3 - 29 Nov 2026: owner-authorized D01-D05 documentation corrections only. Record initial single-branch/multiple-employee direction in MPR-02 and MPR-04; correct functional v1.1 register and actual technical v1.0 inventory; update source paths; designate Markdown canonical and v2.2 DOCX historical; preserve all stable IDs and other requirements. D06-D12 remain open. Full-document approval remains pending.

Use permanent MPR IDs below and original audit IDs in plans. Do not renumber or silently change approved rules. Record owner decision, date, reason and affected IDs in the next revision.

# 01 Product vision and release boundaries

MPR-01 \| Proposed priority: F \| Sources: S1,S2,S5

## Existing foundation

Retain multi-tenant POS foundation; initial store has 3,000+ products, walk-in, regular credit and wholesale customers.

## MPR-01.01 — Target capability

Support complete purchase-to-stock-to-sale-to-collection cycle and supplier settlement; configurable modules for all target businesses. Never hardcode business identities, categories, suppliers, credit terms or tenant-specific workflows.

## MPR-01.02 — Mandatory controls / acceptance

Do not replace existing operational/FBR systems until acceptance and applicable compliance are established.

## MPR-01.03 — Decision pending

Confirm pilot scope, cutover and release priorities.

# 02 Multi-tenancy and configuration

MPR-02 \| Proposed priority: F \| Sources: S1,S4,S6

## Existing foundation

Platform admin business creation, activation, business users and settings exist; isolation not proven.

## MPR-02.01 — Target capability

Keep business_id; configure identity, base currency, locale, timezone, date formats, tax, numbering, payment methods and feature flags; one operational branch per business initially, with multiple individually authorized employees sharing business stock and finances; retain future branch/warehouse readiness without premature rollout. Platform administrators configure packages, assign subscriptions and manage business exceptions. Entitlements include user seats, custom roles, modules and applicable branch, report, notification, API and AI limits. Entry packages may allow one owner login; higher packages allow additional accounts and features. Manual assignment first; automated billing later (proposed).

## MPR-02.02 — Mandatory controls / acceptance

Tenant scope on all data, RLS under actual runtime role, no client-selected authority; preserve historical settings snapshots. Authorized business administrators select base currency; use it consistently across catalogue, purchases, POS, payments, returns, ledgers, expenses, invoices, reports and exports, with currency-aware formatting and precision. Never relabel or silently convert historical amounts. Enforce entitlements and quotas server-side, atomically for seat activation. Audit plan changes; preserve historical records on downgrade, expiry or suspension. Packages cannot bypass applicable fiscal obligations.

## MPR-02.03 — Decision pending

Initial single operational branch confirmed; detailed future multi-branch model/rollout, onboarding and platform support policy remain pending; currency change/migration policy and separate multi-currency scope. Package names, pricing, limits, invitation reservations, trial/renewal/grace, downgrade and expiry access policies remain pending.

# 03 UI/UX and counter experience

MPR-03 \| Proposed priority: C \| Sources: S2,S3,S4

## Existing foundation

Existing Next.js screens and POS; keyboard/scanner workflow incomplete.

## MPR-03.01 — Target capability

Balansa-inspired sidebar: Dashboard, Profile, Company Setup, Product Setup, Sales, Purchases, Stocks, Accounts, Expenses, POS, Reports. Compact tables, filters, status, pagination, consistent forms; POS search left, cart right, totals/payment below.

## MPR-03.02 — Mandatory controls / acceptance

Target approximately 90% familiarity, not measured parity; accessible focus, loading/error states, no unauthorized actions or destructive posted-record deletion.

## MPR-03.03 — Decision pending

Exact shortcuts, printer/scanner models, layouts and user acceptance.

# 04 Company and employees

MPR-04 \| Proposed priority: F \| Sources: S1,S3,S4,S5

## Existing foundation

Multiple users and predefined roles exist; permission enforcement and provisioning incomplete.

## MPR-04.01 — Target capability

Individual employee profiles, active status, role/designation, transaction attribution, manager approvals, activity history; multiple employees at the single initial operational branch, with configurable branch access only when future branch scope is approved. Custom roles and configurable named permissions in the first operational release are agreed in principle, subject to package entitlements. Business admins manage only their own employees and roles; seats and roles are distinct.

## MPR-04.02 — Mandatory controls / acceptance

Server-side named permissions; record requester, approver, receiver, recorder and verifier where applicable; no shared cashier identity. Prevent privilege escalation and removal of the last authorized owner; revoke deactivated access and invalidate stale authorization.

## MPR-04.03 — Decision pending

Role matrix, approval thresholds, separation of duties; payroll later.

# 05 Products and pricing

MPR-05 \| Proposed priority: C \| Sources: S1,S2,S3,S4

## Existing foundation

Product/category CRUD, SKU/barcode, cost and selling prices, archive exist.

## MPR-05.01 — Target capability

Brands, subcategories, variants (size/colour), units/conversions, purchase/wholesale/retail prices, tax/discount categories, imports/exports and barcode labels. Bulk changes by brand/category/subcategory or selected items, fixed or percentage, preview/exclusions/confirm/history/controlled reversal.

## MPR-05.02 — Mandatory controls / acceptance

Example Popular → Ceramics → sale price +2%; no changes before confirmation; historical invoice prices immutable; validate conversion and rounding.

## MPR-05.03 — Decision pending

Price floors, quantity tiers, customer price lists, import validation and price rounding.

# 06 Inventory and stock

MPR-06 \| Proposed priority: F/C \| Sources: S1,S3,S4,S5

## Existing foundation

Signed movement ledger, opening, receiving, sales, returns, adjustment, low-stock and basic valuation exist.

## MPR-06.01 — Target capability

Physical count/audit, discrepancy workflow, damaged/quarantine, reorder recommendations, movement attribution, reconciliation; transfers, reservations, batch/serial/expiry proposed expansion.

## MPR-06.02 — Mandatory controls / acceptance

Every change has movement/source/actor; atomic updates and consistent locking; no unexplained negative stock; saleable stock distinct from damaged.

## MPR-06.03 — Decision pending

Costing method, quantity precision, count freeze and negative-stock policy.

# 07 Purchasing and procurement

MPR-07 \| Proposed priority: C \| Sources: S1,S3,S4,S5

## Existing foundation

Supplier-linked receipt with quantities and costs exists; advanced procurement absent.

## MPR-07.01 — Target capability

Direct purchases, supplier invoice, one invoice per delivery, physical verification against invoice, GRN, discrepancies, cost history, duplicate invoice detection, attachments, taxes/discounts and upfront/partial payments. PO, partial receipt, approvals and goods return notes proposed.

## MPR-07.02 — Mandatory controls / acceptance

Separate physical receipt from financial posting; post stock once; record who received, entered and verified; supplier return and credit linked without duplicate posting.

## MPR-07.03 — Decision pending

PO necessity for pilot, matching tolerances, approval and landed-cost rules.

# 08 Suppliers and accounts payable

MPR-08 \| Proposed priority: C \| Sources: S3,S4,S5

## Existing foundation

Supplier directory and receipts exist; AP ledger absent.

## MPR-08.01 — Target capability

Supplier categories, terms, opening balances, statements, credit limits, installment schedules, advances, payments, allocations, settlements, refunds, purchase credits, aging and reconciliation.

## MPR-08.02 — Mandatory controls / acceptance

Revolving credit: limit PKR 1m, outstanding 700k, available 300k; 500k purchase requires 200k upfront. Payments restore capacity. Installment example: 500k goods, 200k upfront, 300k payable; weekly 20–30k, new purchases increase running balance.

## MPR-08.03 — Decision pending

Allocation order, agreement expiry, overdue handling, approval of exceptions and opening balances.

# 09 Customers and accounts receivable

MPR-09 \| Proposed priority: C \| Sources: S2,S3,S4,S5

## Existing foundation

Customer directory, purchase and return history exist; AR ledger absent.

## MPR-09.01 — Target capability

Retail/wholesale groups, structured site/project reference, credit sales, partial payment, limits, opening balances, later collections, advances, allocations, statements, aging, due dates and reminders.

## MPR-09.02 — Mandatory controls / acceptance

Outstanding derived from posted entries; separate new credit from collections; no over-allocation; authorized credit exceptions only.

## MPR-09.03 — Decision pending

Credit limits, due dates, allocation priority, site-level balances and statement format.

# 10 POS and sales

MPR-10 \| Proposed priority: F/C \| Sources: S1,S2,S3,S4

## Existing foundation

Cart, walk-in/registered sales, discounts, tax, checkout and invoice exist; scanner, idempotency and permissions incomplete.

## MPR-10.01 — Target capability

Keyboard-only checkout, barcode scan, unit selection, retail/wholesale price selection, split/partial/credit payments, hold/resume, awaiting payments. Quotes and sales orders proposed expansion.

## MPR-10.02 — Mandatory controls / acceptance

Server computes totals; sale/stock/internal payment/invoice atomic; durable idempotency; no LLM or notification dependency; printing failure cannot duplicate sale.

## MPR-10.03 — Decision pending

Hold/reservation semantics, discounts, tax and shortcut map.

# 11 Invoices, returns and refunds

MPR-11 \| Proposed priority: F/C \| Sources: S1,S2,S3,S4

## Existing foundation

Invoice search/PDF and linked full/partial returns exist; historical identity mutable.

## MPR-11.01 — Target capability

Immutable invoice snapshots, database numbering, enhanced search by bill/customer/phone/product/SKU/site/date/status/cashier, sorting and print/share. Direct multi-product stock returns with optional references, reason and disposition; linked refunds retained. Customer-linked returns must support selecting multiple original invoices in one return, listing their purchased lines with original prices and remaining returnable quantities.

## MPR-11.02 — Mandatory controls / acceptance

Direct stock return does not automatically refund or reduce AR; prevent duplicate restocking when original invoice identified; use controlled reversal. For multi-invoice returns, retain each original line reference, original discount/tax allocation and currency; validate same customer and tenant, prevent cumulative over-return, and atomically post stock by disposition and linked financial adjustments. Generate one consolidated return document; do not merge different original prices.

## MPR-11.03 — Decision pending

Disposition list, refund calculation, invoice numbering and correction policy; settlement by cash refund, customer balance adjustment or store credit, subject to approved policy.

# 12 Payments, settlements and vouchers

MPR-12 \| Proposed priority: C \| Sources: S1,S3,S4,S5

## Existing foundation

Cash/Card/Other payment recording exists; allocations and vouchers absent.

## MPR-12.01 — Target capability

Incoming/outgoing payments, actual payer/payee, recorder, date/time, method, reference, notes, remaining balance, allocations, advances, reversals, reconciliation; receive/payment vouchers reference same transaction.

## MPR-12.02 — Mandatory controls / acceptance

Never store card credentials; external settlement status distinct from recorded payment; no double posting through vouchers; idempotent callbacks if integrated.

## MPR-12.03 — Decision pending

Cash/bank accounts, allocation and settlement semantics, provider and payment methods.

# 13 Accounting and financial foundation

MPR-13 \| Proposed priority: C/E \| Sources: S3,S4,S5

## Existing foundation

No general ledger, chart of accounts or gross profit implementation found.

## MPR-13.01 — Target capability

Design transaction-derived AR/AP and cash foundations early; proposed chart of accounts, journal vouchers, financial years, period locks, gross profit, P&L and balance sheet.

## MPR-13.02 — Mandatory controls / acceptance

Do not claim full accounting without balanced postings and reconciliation; immutable posted history, reversals and approved costing.

## MPR-13.03 — Decision pending

Accountant to approve double-entry scope, opening balances, period policy, COGS and financial statements.

# 14 Expenses and cash management

MPR-14 \| Proposed priority: C \| Sources: S3,S4,S5

## Existing foundation

Expense and cash register modules not found.

## MPR-14.01 — Target capability

Expense categories, entry, approval, cash/bank accounts, cashier shifts, opening/closing, deposits/withdrawals, expected vs actual, shortage/excess and daily cash reconciliation.

## MPR-14.02 — Mandatory controls / acceptance

Separate expense from supplier settlement; reconcile cash movements to register and ledger; preserve actor and reason.

## MPR-14.03 — Decision pending

Shift policy, cash handover, expense approval and account mappings.

# 15 Reports and dashboard

MPR-15 \| Proposed priority: C \| Sources: S1,S3,S4,S5

## Existing foundation

Basic sales, orders, returns, payment method, low-stock, stock history and valuation reports exist.

## MPR-15.01 — Target capability

Daily sales, paid vs credit, customer credit issued/collected, supplier credit received/payments, expenses, gross profit, AR/AP, stock receipts/discrepancies, employee activity; filters, export, drill-down and favourites.

## MPR-15.02 — Mandatory controls / acceptance

Use branch-local business day and approved definitions; reconcile to ledgers; do not equate sales with cash or collections with new revenue.

## MPR-15.03 — Decision pending

Metric formulas, costing, report access and export format.

# 16 Notifications and preventive controls

MPR-16 \| Proposed priority: C \| Sources: S2,S3,S4,S5

## Existing foundation

Low-stock detection exists; delivery service absent.

## MPR-16.01 — Target capability

Named-customer sale/payment notifications to customer and owner; WhatsApp approved provider preferred, email alternative. Low stock/reorder, credit utilization, overdue alerts and daily management summaries; configurable recipients, delivery log and retry.

## MPR-16.02 — Mandatory controls / acceptance

Post transaction first; notification failure never blocks checkout; restrict recipient access; log queued/sent/delivered if supported/failed.

## MPR-16.03 — Decision pending

Recipient authority, consent, templates, provider, schedule and escalation.

# 17 Security, permissions and accountability

MPR-17 \| Proposed priority: F \| Sources: S4,S6

## Existing foundation

Static audit flags potential cache leak, missing operation permissions, incomplete auth and unverified RLS.

## MPR-17.01 — Target capability

Fix S01/S02/S07/S08/S10/S16; enforce tenant-scoped caches, runtime RLS, membership, permissions, audit events, safe PDF rendering and secure session lifecycle. Check active membership, named permission, entitlement and quota on protected operations; platform administration does not grant unrestricted tenant transaction access.

## MPR-17.02 — Mandatory controls / acceptance

Follow AGENTS.md; no real customer data in prompts/tests; audit sensitive changes and approvals; independent review; critical unverified guarantees block release.

## MPR-17.03 — Decision pending

Runtime role design, session policy, retention and approval matrix.

# 18 Technical and data integrity

MPR-18 \| Proposed priority: F \| Sources: S4,S6

## Existing foundation

Existing FastAPI/SQLAlchemy/PostgreSQL/Supabase and Next.js modular monolith; no rewrite.

## MPR-18.01 — Target capability

Address S03/S04/S05/S06/S12/S14: locking, durable idempotency, immutable invoice snapshots, precision, valuation and recovery; UTC timestamps, tenant-configured currency display, typed references, pagination and monitoring.

## MPR-18.02 — Mandatory controls / acceptance

Use Decimal/NUMERIC, atomic transactions, append-only ledgers, safe migrations and backups; no network calls inside posting transaction.

## MPR-18.03 — Decision pending

Detailed schema, deployment, RPO/RTO, performance targets and recovery design.

# 19 Testing and acceptance

MPR-19 \| Proposed priority: F \| Sources: S1,S4,S6

## Existing foundation

No established business tests, CI or disposable PostgreSQL per latest Codex report.

## MPR-19.01 — Target capability

M0: reproducible environment, isolated DB, backend/frontend/browser tests, CI scans, regression, tenant/RLS/permission, concurrency and migration/recovery tests.

## MPR-19.02 — Mandatory controls / acceptance

Phase 1 end-to-end acceptance plus new module tests; prove rollback, retries, cross-tenant denial, stock and money reconciliation; evidence required, no weakened tests. Test at least two tenant currency settings end-to-end and a customer return across multiple invoices, including different prices for the same SKU and prior partial returns. Test concurrent seat activation, disabled module API denial, unauthorized role changes and downgrade history preservation.

## MPR-19.03 — Decision pending

Test tools and dependencies require approval; independent review and owner acceptance.

# 20 Future scope and exclusions

MPR-20 \| Proposed priority: L \| Sources: S1,S2,S3,S5,S6

## Existing foundation

Original Phase 1 excluded advanced procurement, accounting, branches, offline, subscriptions, AI and integrations.

## MPR-20.01 — Target capability

Evaluate advanced multi-branch, offline sync, FBR, ecommerce, loyalty, mobile, payroll, forecasting and API integrations separately. Automated subscription billing and commercial checkout remain separately scoped; basic package enforcement is in MPR-02.

## MPR-20.02 — Mandatory controls / acceptance

Online-first pending offline spec; AI advisory only; applicable FBR compliance is a launch gate, not optional if legally required.

## MPR-20.03 — Decision pending

Confirm legal obligations, hardware, offline needs, commercial packaging and future scope.

# Release sequencing and approval

Proposed dependency order; no estimates or dates approved.

- M0 — Establish isolated tests, CI, security scanning and baseline evidence.

- Foundation — Repair tenancy, permissions, posting, precision and invoice integrity; demonstrate Phase 1 acceptance.

- Catalogue and stock — Product attributes, bulk pricing, inventory verification and reconciliation.

- Financial transaction foundation — Payment records, allocation, reversals and ledger design before credit workflows.

- Purchasing/AP and sales/AR — Supplier agreements, receiving, customer credit, settlements, direct returns and keyboard POS.

- Cash/expenses, reports and notifications — Reconciled daily operations and preventive controls.

- Pilot and commercialization — Data migration, training, hardware, compliance, restore tests and owner acceptance.

## Owner review sequence

Review modules 01–20 and functional drafts 04A–04J. Record accepted, revised, deferred or rejected requirements and unresolved decisions. Then prepare Document 05 technical architecture and Document 06 implementation roadmap. Do not implement unresolved policies without approval.

## Audit baseline

261 assessments: 75 implemented, 58 partial, 1 backend-only, 125 not found, 2 unverified. Phase 1: 68 implemented, 16 partial, 3 not found, 1 unverified (88). Expansion: 7 implemented, 42 partial, 1 backend-only, 122 not found, 1 unverified (173). These are overlapping static assessments, not release readiness.

# Functional specification register

S7 - Documents 04A-04J v1.1, documentation revision r1 (2026-11-29). These are available review drafts; 04A records decisions agreed in principle, not whole-document implementation approval. Conflicts and pending decisions require owner resolution.

| Document | Actual file | Status |
|---|---|---|
| 04A v1.1 / doc-r1 | [Document_04A_Business_Configuration_v1.1.md](../functional-specifications/Document_04A_Business_Configuration_v1.1.md) | Review draft; detailed policy/implementation approval pending |
| 04B v1.1 / doc-r1 | [Document_04B_Products_and_Pricing_v1.1.md](../functional-specifications/Document_04B_Products_and_Pricing_v1.1.md) | Review draft; detailed policy/implementation approval pending |
| 04C v1.1 / doc-r1 | [Document_04C_Inventory_and_Stock_Management_v1.1.md](../functional-specifications/Document_04C_Inventory_and_Stock_Management_v1.1.md) | Review draft; detailed policy/implementation approval pending |
| 04D v1.1 / doc-r1 | [Document_04D_Financial_Transaction_Foundation_v1.1.md](../functional-specifications/Document_04D_Financial_Transaction_Foundation_v1.1.md) | Review draft; detailed policy/implementation approval pending |
| 04E v1.1 / doc-r1 | [Document_04E_Purchasing_and_Supplier_Accounts_v1.1.md](../functional-specifications/Document_04E_Purchasing_and_Supplier_Accounts_v1.1.md) | Review draft; detailed policy/implementation approval pending |
| 04F v1.1 / doc-r1 | [Document_04F_POS_and_Customer_Accounts_v1.1.md](../functional-specifications/Document_04F_POS_and_Customer_Accounts_v1.1.md) | Review draft; detailed policy/implementation approval pending |
| 04G v1.1 / doc-r1 | [Document_04G_Invoices_Returns_and_Refunds_v1.1.md](../functional-specifications/Document_04G_Invoices_Returns_and_Refunds_v1.1.md) | Review draft; detailed policy/implementation approval pending |
| 04H v1.1 / doc-r1 | [Document_04H_Payments_Expenses_and_Accounting_v1.1.md](../functional-specifications/Document_04H_Payments_Expenses_and_Accounting_v1.1.md) | Review draft; detailed policy/implementation approval pending |
| 04I v1.1 / doc-r1 | [Document_04I_Reporting_and_Notifications_v1.1.md](../functional-specifications/Document_04I_Reporting_and_Notifications_v1.1.md) | Review draft; detailed policy/implementation approval pending |
| 04J v1.1 / doc-r1 | [Document_04J_FBR_Integration_and_Operations_v1.1.md](../functional-specifications/Document_04J_FBR_Integration_and_Operations_v1.1.md) | Review draft; detailed policy/implementation approval pending |

## Technical specification register

S8 - TS-01-TS-10 v1.0, documentation revision r1 (2026-11-29). Available logical designs and proposed contracts, not approved implementation contracts. Document 05 architecture and Document 06 roadmap remain pending; these drafts do not replace them.

| Document | Actual file | Status |
|---|---|---|
| TS-01 v1.0 / doc-r1 | [TS-01_Business_Configuration_v1.0.md](../technical-specifications/TS-01_Business_Configuration_v1.0.md) | Review draft; implementation approval pending |
| TS-02 v1.0 / doc-r1 | [TS-02_Products_and_Pricing_v1.0.md](../technical-specifications/TS-02_Products_and_Pricing_v1.0.md) | Review draft; implementation approval pending |
| TS-03 v1.0 / doc-r1 | [TS-03_Inventory_and_Stock_Management_v1.0.md](../technical-specifications/TS-03_Inventory_and_Stock_Management_v1.0.md) | Review draft; implementation approval pending |
| TS-04 v1.0 / doc-r1 | [TS-04_Financial_Transaction_Foundation_v1.0.md](../technical-specifications/TS-04_Financial_Transaction_Foundation_v1.0.md) | Review draft; implementation approval pending |
| TS-05 v1.0 / doc-r1 | [TS-05_Purchasing_and_Supplier_Accounts_v1.0.md](../technical-specifications/TS-05_Purchasing_and_Supplier_Accounts_v1.0.md) | Review draft; implementation approval pending |
| TS-06 v1.0 / doc-r1 | [TS-06_POS_and_Customer_Accounts_v1.0.md](../technical-specifications/TS-06_POS_and_Customer_Accounts_v1.0.md) | Review draft; implementation approval pending |
| TS-07 v1.0 / doc-r1 | [TS-07_Invoices_Returns_and_Refunds_v1.0.md](../technical-specifications/TS-07_Invoices_Returns_and_Refunds_v1.0.md) | Review draft; implementation approval pending |
| TS-08 v1.0 / doc-r1 | [TS-08_Payments_Expenses_and_Accounting_v1.0.md](../technical-specifications/TS-08_Payments_Expenses_and_Accounting_v1.0.md) | Review draft; implementation approval pending |
| TS-09 v1.0 / doc-r1 | [TS-09_Reporting_and_Notifications_v1.0.md](../technical-specifications/TS-09_Reporting_and_Notifications_v1.0.md) | Review draft; implementation approval pending |
| TS-10 v1.0 / doc-r1 | [TS-10_FBR_Integration_and_Operations_v1.0.md](../technical-specifications/TS-10_FBR_Integration_and_Operations_v1.0.md) | Review draft; implementation approval pending |

## Traceability appendix

The following appendix preserves every original audit assessment ID, feature and status, grouped by audit module. It is historical evidence, not a list of approved implementation tasks. New MPR IDs above group the product direction; detailed one-to-one acceptance criteria will be assigned in Document 04.

## Audit reference — Platform

**PH1-01.01** Secure platform administrator authentication — PARTIAL

**PH1-01.02** Create and view businesses — IMPLEMENTED

**PH1-01.03** Activate and deactivate businesses — IMPLEMENTED

**PH1-01.04** View business information and associated users — IMPLEMENTED

## Audit reference — Tenant

**PH1-02.01** Every business-owned record is associated with the correct business — PARTIAL

**PH1-02.02** Backend operations enforce tenant ownership — IMPLEMENTED

**PH1-02.03** Products, customers, suppliers, orders, invoices, inventory, users, reports, and settings are isolated — PARTIAL

**PH1-02.04** Manipulating record IDs must not expose another tenant's data — UNVERIFIED

## Audit reference — Users

**PH1-03.01** Platform and business user authentication — PARTIAL

**PH1-03.02** Multiple users per business — IMPLEMENTED

**PH1-04.03** Owner/Admin, Manager, Cashier, and Inventory Manager roles — PARTIAL

**PH1-04.04** Operation-level permission enforcement — PARTIAL

**PH1-04.05** Backend authorization, not only frontend visibility controls — PARTIAL

**ERP-J-01** Individual employee profiles — PARTIAL

**ERP-J-02** Roles and granular permissions — PARTIAL

**ERP-J-03** Employee transaction attribution — PARTIAL

**ERP-J-04** Before/after change history — NOT_FOUND

**ERP-J-05** Stock receiving accountability — PARTIAL

**ERP-J-06** Physical stock receiver versus system entry operator — NOT_FOUND

**ERP-J-07** Independent stock verification — NOT_FOUND

**ERP-J-08** Approval of discrepancies — NOT_FOUND

**ERP-J-09** Financial correction approvals — NOT_FOUND

**ERP-J-10** Price change approvals — NOT_FOUND

**ERP-J-11** Employee activity reports — NOT_FOUND

**ERP-J-12** Prevention of unauthorized deletion — PARTIAL

**ERP-J-13** Business-specific approval rules — NOT_FOUND

## Audit reference — Products

**PH1-05.01** Product creation, viewing, editing, searching, filtering, and archiving — IMPLEMENTED

**PH1-06.02** Product categories — IMPLEMENTED

**PH1-05.03** Name, SKU, barcode, category, cost price, selling price, tax rate, status, current stock, and low-stock threshold — IMPLEMENTED

**PH1-05.04** Historical transaction references remain valid after product archiving — IMPLEMENTED

**ERP-A-01** Categories and subcategories — PARTIAL

**ERP-A-02** Brands and manufacturers — NOT_FOUND

**ERP-A-03** Sizes, colours, variants, and custom fields — NOT_FOUND

**ERP-A-04** Units of measurement and unit conversions — NOT_FOUND

**ERP-A-05** Purchase, wholesale, and retail prices — PARTIAL

**ERP-A-06** Barcode generation and scanning — PARTIAL

**ERP-A-07** Bulk product import and export — NOT_FOUND

**ERP-A-08** Bulk price updates by brand, category, subcategory, or selected products — NOT_FOUND

**ERP-A-09** Percentage and fixed-amount price changes — NOT_FOUND

**ERP-A-10** Price change previews and history — NOT_FOUND

**ERP-A-11** Historical invoice price preservation — IMPLEMENTED

**ERP-A-12** Customer-specific and quantity-based pricing — NOT_FOUND

**SUP-EXTRA-01** Product-supplier association management — BACKEND_ONLY

## Audit reference — Suppliers

**PH1-07.01** Supplier name, phone, email, address, notes, and status — IMPLEMENTED

**ERP-D-01** Supplier financial ledgers — NOT_FOUND

**ERP-D-02** Opening balances — NOT_FOUND

**ERP-D-03** Credit agreements and limits — NOT_FOUND

**ERP-D-04** Outstanding payable and available credit calculations — NOT_FOUND

**ERP-D-05** Recurring payment schedules — NOT_FOUND

**ERP-D-06** Partial and full payments — NOT_FOUND

**ERP-D-07** Additional purchases during repayment — NOT_FOUND

**ERP-D-08** Supplier advances — NOT_FOUND

**ERP-D-09** Invoice payment allocation — NOT_FOUND

**ERP-D-10** Supplier settlements — NOT_FOUND

**ERP-D-11** Supplier refunds — NOT_FOUND

**ERP-D-12** Purchase return credits — NOT_FOUND

**ERP-D-13** Due dates and overdue payments — NOT_FOUND

**ERP-D-14** Supplier statements — NOT_FOUND

**ERP-D-15** Payables aging reports — NOT_FOUND

**ERP-D-16** Credit utilization warnings — NOT_FOUND

**ERP-D-17** Account reconciliation — NOT_FOUND

## Audit reference — Receiving

**PH1-08.02** Supplier-linked stock receipts — IMPLEMENTED

**PH1-08.03** Receipt date, products, quantities, and costs — IMPLEMENTED

**PH1-08.04** Automatic stock increases and inventory movement records — IMPLEMENTED

**ERP-C-01** Direct purchases — PARTIAL

**ERP-C-02** Purchase orders — NOT_FOUND

**ERP-C-03** Supplier invoices — PARTIAL

**ERP-C-04** Goods Received Notes (GRN) — PARTIAL

**ERP-C-05** Supplier invoice and physical stock verification — NOT_FOUND

**ERP-C-06** Partial receiving — PARTIAL

**ERP-C-07** Purchase returns and Goods Return Notes — NOT_FOUND

**ERP-C-08** Duplicate supplier invoice detection — NOT_FOUND

**ERP-C-09** Supplier invoice attachments — NOT_FOUND

**ERP-C-10** Purchase cost history — PARTIAL

**ERP-C-11** Purchase approvals — NOT_FOUND

**ERP-C-12** Purchase taxes and discounts — NOT_FOUND

**ERP-C-13** Upfront and partial payments — NOT_FOUND

## Audit reference — Inventory

**PH1-09.01** Opening stock — IMPLEMENTED

**PH1-09.02** Stock received and purchased — IMPLEMENTED

**PH1-09.03** Stock sold — IMPLEMENTED

**PH1-09.04** Stock returned — IMPLEMENTED

**PH1-09.05** Stock adjustments in and out — PARTIAL

**PH1-09.06** Damaged and lost stock — IMPLEMENTED

**PH1-09.07** Current stock — IMPLEMENTED

**PH1-09.08** Low-stock detection — IMPLEMENTED

**PH1-10.09** Inventory movement history — IMPLEMENTED

**PH1-10.10** Movement type, product, business, quantity change, related transaction, responsible user, timestamp, and notes — PARTIAL

**ERP-B-01** Transaction-based inventory ledger — IMPLEMENTED

**ERP-B-02** Configurable low-stock thresholds — IMPLEMENTED

**ERP-B-03** Reorder levels and replenishment recommendations — NOT_FOUND

**ERP-B-04** Stock counting and physical inventory audits — NOT_FOUND

**ERP-B-05** Stock discrepancy detection — NOT_FOUND

**ERP-B-06** Damaged and quarantined inventory — PARTIAL

**ERP-B-07** Negative stock prevention — PARTIAL

**ERP-B-08** Stock valuation and costing — PARTIAL

**ERP-B-09** Multiple warehouses and stock transfers — NOT_FOUND

**ERP-B-10** Batch, serial number, and expiry tracking — NOT_FOUND

**ERP-B-11** Stock movement employee attribution — PARTIAL

## Audit reference — Pos

**PH1-11.01** Product search and barcode scanning — PARTIAL

**PH1-11.02** Cart management — IMPLEMENTED

**PH1-11.03** Quantity updates and item removal — IMPLEMENTED

**PH1-11.04** Walk-in and registered customer sales — IMPLEMENTED

**PH1-11.05** Discounts and taxes — IMPLEMENTED

**PH1-12.06** Checkout — PARTIAL

**PH1-12.07** Order and order item creation — IMPLEMENTED

**PH1-12.08** Automatic inventory reduction — IMPLEMENTED

**PH1-12.09** SALE inventory movements — IMPLEMENTED

**PH1-12.10** Coordinated creation of payment and invoice records — IMPLEMENTED

**ERP-F-01** Keyboard-first checkout — PARTIAL

**ERP-F-02** Predictable keyboard focus and shortcuts — NOT_FOUND

**ERP-F-03** Barcode scanner compatibility — NOT_FOUND

**ERP-F-04** Retail and wholesale pricing — PARTIAL

**ERP-F-05** Unit selection — NOT_FOUND

**ERP-F-06** Split payments — NOT_FOUND

**ERP-F-07** Credit sales — NOT_FOUND

**ERP-F-08** Held and resumed sales — NOT_FOUND

**ERP-F-09** Awaiting POS payments — NOT_FOUND

**ERP-F-10** Quotations and sales orders — NOT_FOUND

**ERP-F-11** Advanced invoice search by bill number, customer, phone, date, product, payment status, cashier, and site/project reference — PARTIAL

**ERP-F-12** Invoice printing and sharing — PARTIAL

**ERP-F-13** Historical transaction integrity — PARTIAL

## Audit reference — Payments

**PH1-13.01** Cash, Card, and Other payment methods — IMPLEMENTED

**PH1-13.02** Payment amount, method, status, and optional reference — IMPLEMENTED

**ERP-H-01** Related invoice or account — PARTIAL

**ERP-H-02** Amount — IMPLEMENTED

**ERP-H-03** Payment date and time — PARTIAL

**ERP-H-04** Payment method — IMPLEMENTED

**ERP-H-05** Payment reference — IMPLEMENTED

**ERP-H-06** Actual payer and recipient — NOT_FOUND

**ERP-H-07** Employee who recorded the payment — PARTIAL

**ERP-H-08** Comments and notes — NOT_FOUND

**ERP-H-09** Remaining outstanding balance — NOT_FOUND

**ERP-H-10** Payment allocations — NOT_FOUND

**ERP-H-11** Reversal and correction history — NOT_FOUND

**ERP-H-12** Incoming payments — PARTIAL

**ERP-H-13** Outgoing payments — PARTIAL

**ERP-H-14** Receive vouchers — NOT_FOUND

**ERP-H-15** Payment vouchers — NOT_FOUND

**ERP-H-16** Journal vouchers — NOT_FOUND

**ERP-H-17** Unallocated payments — NOT_FOUND

**ERP-H-18** Payment reconciliation — NOT_FOUND

## Audit reference — Invoices

**PH1-14.01** Automatic invoice generation — IMPLEMENTED

**PH1-14.02** Invoice search and filtering — IMPLEMENTED

**PH1-14.03** Order and customer association — IMPLEMENTED

**PH1-14.04** Printing and PDF downloads — IMPLEMENTED

**PH1-14.05** Configurable business identity and invoice prefix — IMPLEMENTED

**PH1-14.06** Historical invoice integrity — PARTIAL

## Audit reference — Returns

**PH1-15.01** Returns against completed invoices/orders — IMPLEMENTED

**PH1-15.02** Full and partial returns — IMPLEMENTED

**PH1-15.03** Returned quantity and reason — IMPLEMENTED

**PH1-15.04** Refund amount and method — IMPLEMENTED

**PH1-15.05** Return and refund history — IMPLEMENTED

**PH1-15.06** Restock Yes/No decision — IMPLEMENTED

**PH1-15.07** Automatic inventory correction where appropriate — IMPLEMENTED

**ERP-G-01** Existing invoice-linked returns — IMPLEMENTED

**ERP-G-02** Direct/unreferenced stock returns involving multiple products — NOT_FOUND

**ERP-G-03** Optional customer and reference information — PARTIAL

**ERP-G-04** Return reasons and stock disposition — PARTIAL

**ERP-G-05** Saleable, damaged, and quarantined stock — PARTIAL

**ERP-G-06** Stock-only returns without automatic financial refunds — NOT_FOUND

**ERP-G-07** Duplicate restocking prevention — PARTIAL

**ERP-G-08** Purchase returns — NOT_FOUND

**ERP-G-09** Customer refunds and account credits — PARTIAL

**ERP-G-10** Approval controls — NOT_FOUND

## Audit reference — Customers

**PH1-16.01** Walk-in and registered customers — IMPLEMENTED

**PH1-16.02** Name, phone, email, customer type, and notes — IMPLEMENTED

**PH1-16.03** Purchase history — IMPLEMENTED

**PH1-16.04** Total orders, total purchases, last purchase, and returns — IMPLEMENTED

**PH1-16.05** Transaction-derived customer statistics — IMPLEMENTED

**ERP-E-01** Customer credit sales — NOT_FOUND

**ERP-E-02** Partial payment during checkout — NOT_FOUND

**ERP-E-03** Opening balances — NOT_FOUND

**ERP-E-04** Customer credit limits — NOT_FOUND

**ERP-E-05** Outstanding balances — NOT_FOUND

**ERP-E-06** Subsequent payment collection — NOT_FOUND

**ERP-E-07** Payments against multiple invoices — NOT_FOUND

**ERP-E-08** Advance payments and deposits — NOT_FOUND

**ERP-E-09** Customer settlements — NOT_FOUND

**ERP-E-10** Customer refunds — PARTIAL

**ERP-E-11** Due dates and overdue balances — NOT_FOUND

**ERP-E-12** Customer account ledgers — NOT_FOUND

**ERP-E-13** Customer statements — NOT_FOUND

**ERP-E-14** Receivables aging reports — NOT_FOUND

**ERP-E-15** Site/project references — NOT_FOUND

**ERP-E-16** Payment reminders — NOT_FOUND

## Audit reference — Reports

**PH1-17.01** Today, Yesterday, This Week, This Month, This Year, and Custom Date Range filters — IMPLEMENTED

**PH1-17.02** Total sales — IMPLEMENTED

**PH1-17.03** Number of orders — IMPLEMENTED

**PH1-17.04** Products sold — IMPLEMENTED

**PH1-17.05** Returns and refunds — IMPLEMENTED

**PH1-17.06** Average order value — IMPLEMENTED

**PH1-17.07** Low-stock count — IMPLEMENTED

**PH1-18.08** Sales trends — IMPLEMENTED

**PH1-18.09** Top-selling products — IMPLEMENTED

**PH1-18.10** Sales by customer — IMPLEMENTED

**PH1-18.11** Sales by payment method — IMPLEMENTED

**PH1-18.12** Inventory status — IMPLEMENTED

**PH1-18.13** Low-stock products — IMPLEMENTED

**PH1-18.14** Inventory movement history — IMPLEMENTED

**PH1-18.15** Basic inventory valuation — IMPLEMENTED

**ERP-K-01** Daily sales — PARTIAL

**ERP-K-02** Paid sales versus credit sales — NOT_FOUND

**ERP-K-03** Customer credit issued — NOT_FOUND

**ERP-K-04** Customer credit collected — NOT_FOUND

**ERP-K-05** Supplier credit received — NOT_FOUND

**ERP-K-06** Supplier payments — NOT_FOUND

**ERP-K-07** Daily expenses — NOT_FOUND

**ERP-K-08** Gross profit — NOT_FOUND

**ERP-K-09** Outstanding customer balances — NOT_FOUND

**ERP-K-10** Outstanding supplier balances — NOT_FOUND

**ERP-K-11** Stock received — PARTIAL

**ERP-K-12** Inventory discrepancies — NOT_FOUND

**ERP-K-13** Employee activity — NOT_FOUND

**ERP-K-14** Low-stock and replenishment alerts — PARTIAL

**ERP-K-15** Credit limit alerts — NOT_FOUND

**ERP-K-16** Upcoming and overdue payment alerts — NOT_FOUND

**ERP-K-17** Customer and owner transaction notifications — NOT_FOUND

**ERP-K-18** Scheduled daily management summaries — NOT_FOUND

**ERP-K-19** Configurable authorized recipients — NOT_FOUND

**ERP-K-20** WhatsApp and email delivery — NOT_FOUND

**ERP-K-21** Notification delivery logs and retries — NOT_FOUND

**ERP-K-22** Favourite reports — NOT_FOUND

**ERP-K-23** Report exports — NOT_FOUND

## Audit reference — Settings

**PH1-19.01** Business name and logo — IMPLEMENTED

**PH1-19.02** Address, phone, and email — IMPLEMENTED

**PH1-19.03** Currency — PARTIAL

**PH1-19.04** Basic tax configuration — IMPLEMENTED

**PH1-19.05** Invoice prefix — IMPLEMENTED

**PH1-19.06** Receipt and invoice business details — IMPLEMENTED

## Audit reference — Testing

**PH1-20.01** Input validation — PARTIAL

**PH1-20.02** Permission tests — NOT_FOUND

**PH1-20.03** Tenant-isolation tests — NOT_FOUND

**PH1-20.04** Error handling — PARTIAL

**PH1-20.05** UI completeness — PARTIAL

**PH1-20.06** End-to-end workflow testing — NOT_FOUND

## Audit reference — Accounting

**ERP-I-01** Expenses and expense categories — NOT_FOUND

**ERP-I-02** Cash and bank accounts — NOT_FOUND

**ERP-I-03** Cash register opening and closing — NOT_FOUND

**ERP-I-04** Cashier shifts — NOT_FOUND

**ERP-I-05** Cash deposits and withdrawals — NOT_FOUND

**ERP-I-06** Expected versus actual cash — NOT_FOUND

**ERP-I-07** Cash shortage and excess records — NOT_FOUND

**ERP-I-08** Chart of accounts — NOT_FOUND

**ERP-I-09** Financial years and period locking — NOT_FOUND

**ERP-I-10** General ledger readiness — NOT_FOUND

**ERP-I-11** Gross profit calculation — NOT_FOUND

**ERP-I-12** Profit and loss reporting — NOT_FOUND

**ERP-I-13** Balance sheet readiness — NOT_FOUND

## Audit reference — Operations

**ERP-L-01** Multi-business configuration — PARTIAL

**ERP-L-02** Business-specific feature flags — NOT_FOUND

**ERP-L-03** Branch and warehouse readiness — NOT_FOUND

**ERP-L-04** Printing templates — PARTIAL

**ERP-L-05** Document numbering — PARTIAL

**ERP-L-06** Configurable taxes and currencies — PARTIAL

**ERP-L-07** Configurable payment methods — NOT_FOUND

**ERP-L-08** Data import history — NOT_FOUND

**ERP-L-09** Data export — NOT_FOUND

**ERP-L-10** Backup and recovery — UNVERIFIED

**ERP-L-11** Monitoring and error logging — PARTIAL

**ERP-L-12** API integration readiness — PARTIAL

**ERP-L-13** FBR integration readiness for a future phase only — NOT_FOUND
