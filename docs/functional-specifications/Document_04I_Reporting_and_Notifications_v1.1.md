# Reporting & notifications

DOCUMENT 04I / VERSION 1.1 / Draft for owner review

## 04I.1 — Scope and baseline

References: Master Product Requirements v2.3, MPR-15–19; 04A–04H. Basic sales, returns, payment method, stock history, low-stock and valuation reports exist; notification delivery is absent in the documented baseline. Extend existing reports without duplicating transaction records. Runtime validation remains pending.

## 04I.2 — Dashboard and metric definitions

Show daily net sales, paid against current sales, new customer credit, collections of prior credit, supplier credit received, supplier payments, expenses, gross profit, AR/AP balances, receipts and discrepancies. Separate period flows from as-of balances. Use approved local business-day boundaries, currency and costing policies; show report cutoff and refresh time.

Net sales exclude collected tax and deduct discounts and posted returns; gross profit = net sales − net COGS. Confirmed receipts and disbursements derive from payment postings, not invoice totals. Prior-credit collections are not new sales; supplier payments are not expenses. Advances applied are not new cash receipts. Separate pending external settlements and internal transfers. Label incomplete profit reports; reconcile all metrics to source ledgers.

## 04I.3 — Report catalogue and navigation

Sales: invoice/line totals, returns, retail/wholesale, product/category/brand and cashier activity. Purchasing: supplier purchases, receipt quantities, discrepancies and acquisition cost. Inventory: saleable and other dispositions, movement history, valuation including archived stock, low stock and slow-moving items under approved definitions.

Customer and supplier accounts: open invoices, aging by due date, advances, statements, credit utilization and installments. Finance: cash/bank movement, expenses, gross profit and reconciliation; complete statements only when accounting coverage is approved. Employee activity: sales, discounts, returns, adjustments, receiving and cash variances; attribute actual actor, not merely record owner.

## 04I.4 — Filters, drill-down and exports

Support today, yesterday, week, month, year and custom periods; applicable product, category, brand, party, employee, status, account and enabled location filters. Use consistent filters across totals, charts, detail and exports. Provide saved favourites scoped to user and tenant. Drill down to authorized source documents; paginate detail and large exports. Export PDF and spreadsheet with currency, timezone, filters and cutoff; protect against spreadsheet formula injection.

## 04I.5 — Preventive alerts

Configure low-stock/reorder thresholds, supplier and customer credit utilization, upcoming and overdue payments, installment due dates, unresolved receipt discrepancies and cash variances. Evaluate committed balances and eligible stock; distinguish warning from blocking business rules. Alert records include tenant, rule, source, severity, detected time, recipient, status and resolution history.

Deduplicate repeated alerts for the same condition; reopen or escalate only under configured policy. Resolve when the underlying condition clears or authorized review records a resolution. Acknowledgment does not change stock, money or obligations. Proposed in-app alerts first, with external delivery where configured.

## 04I.6 — Customer and management notifications

For named-customer posted sales and payments, support notifications to the customer and authorized owner/management recipients. Include appropriate invoice/payment reference, amount, currency and relevant balance only when permitted. Use verified contact details, consent and channel preferences; do not send customer financial details to unauthorized recipients. WhatsApp via approved provider preferred; email alternative. Templates and language configurable.

Daily management summary: scheduled in tenant timezone, with reporting period, sales, paid sales, new credit, collections, supplier credit/payments, expenses, gross profit, outstanding AR/AP, stock receipts and exceptions. Distinguish gross profit from net profit and confirmed money movements. Recipients, timing, escalation and any external authority reporting require explicit approval; no automatic regulator delivery assumed.

## 04I.7 — Delivery lifecycle and security

Post business transaction first; create durable notification intent linked to committed source event. Dispatch asynchronously outside posting transaction. Track queued, sent, delivered where supported, failed and suppressed states; record attempts, provider reference, timestamps and safe error details. Use tenant/event/recipient/channel deduplication, bounded retries, backoff and authorized replay; reconcile ambiguous provider responses. Delivery failure never rolls back checkout or creates a second financial posting.

Enforce active tenant membership, named report/export permissions and package entitlements at backend and delivery time. Restrict costs, profit, employee data and party balances. Recheck recipient access for scheduled jobs; revoke stale links and avoid sensitive data in logs. Audit template, schedule, recipient and rule changes. No cross-tenant aggregation for ordinary business users.

## 04I.8 — Acceptance criteria

- For sample sales of 450,000, paid against current sales 280,000 and new credit 170,000, verify totals reconcile. Prior-credit collections of 90,000 produce 370,000 confirmed incoming payments in this simplified example, not 540,000 sales. Exclude advances applied and pending payments from new cash receipts.

- Verify supplier credit of 320,000 and payments of 120,000 remain separate metrics; reconcile outstanding balances to AP and AR as of cutoff. Verify returns, discounts, tax, COGS and expenses against approved ledger rules.

- Verify local midnight boundaries, historical currency, archived stock valuation, aging buckets, filters, pagination, drill-down and export totals. Test permissions, entitlements, tenant isolation and revoked access.

- Trigger low-stock, credit threshold, overdue, receiving and cash variance alerts; verify deduplication, acknowledgment, resolution and escalation. Confirm alert acknowledgment cannot modify financial or stock records.

- Verify named-customer sale/payment notifications, recipient restrictions, opt-out, scheduled daily summaries, provider failures, retry/replay and delivery status. Confirm rollback produces no dispatch and duplicate events do not create duplicate notification intents.

- Verify reporting under concurrent posting and large datasets with isolated PostgreSQL and synthetic records; define measurable latency and freshness targets in technical design. No runtime acceptance claimed.

## 04I.9 — Decisions and dependencies

Proposed first operational release: reconciled dashboard, essential reports, drill-down, exports, in-app alerts, named-customer notifications and scheduled management summaries. Advanced analytics, forecasting, custom report builder and automated external reporting follow separately approved scope.

Pending owner decisions: metric definitions and aging buckets, reporting access, export formats, alert thresholds, escalation, recipient authority, consent, templates, provider, schedule and retention. Costing and accounting recognition require owner/accountant approval. Dependencies: 04A permissions/entitlements; 04B–04C product/stock; 04D–04H financial and operational postings; 04J fiscal integration. M0 tests and approved technical design precede implementation. Subscription entitlements are incorporated in Master v2.3; detailed policy remains pending. Draft only; no implementation authorization.

## 04I.10 — Reference reconciliation (28 November 2026)

Report hub follows screenshot 573 grouped cards and star favourites. Visible catalogue: Customer Outstanding Balance, Deleted Sale Invoices (use voided/reversed audit, not hard deletion), Sale Return, Customer Aging Detail/Summary, Customer Wise Profit, Product Wise Profit, User Sale Activity, Due Sale Invoices, Sales Analysis, Sale and Return Activity, Sale Invoice Detail by Product; Purchase Order Detail by Product, Purchase Analysis, Purchase Reports, Due Purchase Orders, Purchase Return, Vendor Wise Product Purchase, Goods Received Notes; Profit & Loss, Profitability, Balance Sheet, Business Summary; Vendor Ledger, Trial Balance, Chart of Accounts Sheet, Expense Report; Stock Tracking, Stock Valuation, All Stock, Low Stock. Full report parameters and lower off-screen catalogue not visible. Notifications are prior requirements, not screenshot-derived.

See [reference index](../references/module-09/README.md). Screenshot observations are limited to visible controls and labels; underlying behavior is proposed.

| Reference | Visible capability | Ownership | Status |
|---|---|---|---|
| Screenshot (566).png | POS summary: selection, code/customer/date/total/due/status, print options | Cross-reference | Target; not tested |
| Screenshot (573).png | Report catalogue: favourites; Sales, Purchases, Business Overview, Chart of Accounts, Inventory groups; named reports below | Primary | Target; not tested |

## 04I.11 — Target feature register

| ID | Feature | Release intent | Acceptance |
|---|---|---|---|
| M09-F01 | Dashboard metrics | Initial candidate; approval required | 450k sales +90k prior collections not 540k sales |
| M09-F02 | Report catalogue/favourites | Initial candidate; approval required | Revoked report hidden and API denied |
| M09-F03 | Sales reports | Initial candidate; approval required | Returns and discounts reconcile |
| M09-F04 | Purchase reports | Initial candidate; approval required | Receipt not duplicate purchase |
| M09-F05 | Inventory reports | Initial candidate; approval required | Valuation ties to ledger |
| M09-F06 | Accounting reports | Phased / policy gated | Balanced trial balance |
| M09-F07 | Export/drill-down | Initial candidate; approval required | Export totals equal same cutoff report |
| M09-F08 | Preventive alert | Initial candidate; approval required | Repeated event no duplicate alert |
| M09-F09 | Alert resolution | Initial candidate; approval required | No financial mutation |
| M09-F10 | Customer notification | Initial candidate; approval required | Rollback produces no notification |
| M09-F11 | Daily summary schedule | Initial candidate; approval required | Timezone cutoff correct |
| M09-F12 | Delivery retry | Initial candidate; approval required | Ambiguous delivery reconciled before retry |

All earlier requirements remain in force except explicit clarifications above. Initial candidates are not approved implementation scope. One operational branch, tenant isolation and package checks apply. No code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-09 reference index](../references/module-09/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
