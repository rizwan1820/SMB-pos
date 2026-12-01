# POS & customer accounts

DOCUMENT 04F  /  VERSION 1.1  /  Draft for owner review

## 04F.1 — Scope and baseline

References: Master Product Requirements v2.3, MPR-09–12, 17–19; 04A–04E. Retain existing cart, walk-in and registered customers, checkout, invoice generation and purchase history. Extend to credit sales, customer receivables (AR), fast checkout and settlements. Existing features are source-audited, not runtime-certified.

Navigation: Sales \> Customers, Customer Categories, Quotations, Sales Orders, Sales Invoices, Customer Payments, Settlements and Statements. POS \> New Sale, Held Sales, Sales History, Awaiting Payment, Returns and Daily Summary. Quotations and order fulfillment are proposed phased extensions.

## 04F.2 — Customer profile and credit policies

Maintain customer identity, phone, email, address, category, tax details where applicable, notes, status, credit limit, payment terms and optional structured site/project references. Support walk-in, regular retail and wholesale customers using configurable categories. Archive without losing history. Search by name, phone and customer reference; show purchase, return and payment history.

Credit requires an identified customer with authorized terms. Walk-in sales are fully settled by default. Show outstanding, available credit, overdue amounts, advances and due dates. Opening balances use authorized dated entries and reconciliation; no direct balance editing. Customer credit terms, price lists and limits are tenant-configurable.

## 04F.3 — Checkout and keyboard workflow

Search by name, SKU or barcode; add the intended sellable variant, choose unit, enter quantity, select customer and permitted retail/wholesale price, apply discounts and taxes, review totals and choose payment. Support keyboard-only completion, visible focus, predictable Tab/Shift+Tab, result and cart navigation, quantity editing, remove, customer search, payment and print shortcuts. Scanner input must not trigger unintended shortcuts.

Use server-authoritative prices, conversion factors, tax, discounts and totals. Validate price floors and approval limits. Show stale-price or stock changes before confirmation. Draft/held carts can be resumed or discarded; do not post stock or financial entries. Stock reservation for held carts is pending. Confirm final sale explicitly and show invoice/receipt result; printing failure must not duplicate or undo the sale.

## 04F.4 — Payments and credit exposure

Support full cash/bank/card or configured method, split tender, partial payment and credit. Example: invoice 50,000, confirmed payment 20,000, new receivable 30,000. A later collection of 10,000 leaves 20,000 outstanding and is not new sales revenue. Use business currency and immutable transaction snapshots.

Available credit = max(0, approved limit minus eligible outstanding exposure). Check exposure atomically with posting; warn near limits and require action-bound approval for authorized exceptions. Due dates follow approved customer terms. Pending external payments are not confirmed receipts; track settlement separately and reconcile. Never store card credentials.

## 04F.5 — Collections and customer statements

Record payment amount, currency, date, method, account, reference, payer, recipient, recorder and notes. Allocate to one or multiple invoices; support partial settlements and unapplied advances. Proposed default: oldest due first with authorized manual allocation. Prevent over-allocation, duplicate collections and cross-customer allocations. Overpayments remain identifiable customer credit until applied or refunded.

Statement shows opening balance, invoices, returns/credit notes, collections, allocations, advances, running balance and closing balance. Provide invoice-level outstanding, aging, overdue dates, date/site filters, export and authorized sharing. Reconcile AR to the control account. Site-level credit limits and balances are pending.

## 04F.6 — Posting, permissions and recovery

Check active tenant membership, package entitlements and named permissions for sales, credit, discounts, collections, exports and overrides. Record cashier, approver and source references. Lock stock and customer exposure consistently; prevent negative saleable stock by default. Post local sale, stock, invoice, receivable, confirmed local payment and journal effects atomically. Use durable idempotency and safe recovery after ambiguous responses.

External payments use durable pending/reconciliation states outside database transactions. No duplicate posting on retry, double click or callback replay. Finalized sales are immutable; corrections and multi-invoice returns follow 04G. Preserve original invoice prices, taxes, discounts and cost snapshots. No offline posting until separately approved.

## 04F.7 — Management reporting and alerts

Daily POS summary distinguishes sales, confirmed receipts, new customer credit, collections of prior credit, refunds and outstanding receivables. Filter by cashier, customer, date, payment method and status. Show credit utilization, overdue aging and customer history. Notifications are configurable and nonblocking; invoice sharing, reminders and delivery history follow 04I.

## 04F.8 — Acceptance criteria

Complete keyboard-only sale and barcode scan; verify retail/wholesale and unit conversion, discount approval, server totals and stock reduction. Test held cart resume, stale price and insufficient stock. Verify cash, split, partial and credit sales; 50,000/20,000 example and later 10,000 collection reconcile without duplicate revenue.

Concurrent credit sales cannot exceed approved exposure without authorized exception. Verify allocation across invoices, advances, aging, statements and reversals; reject cross-tenant/customer IDs, unauthorized discounts and stale approvals. Test retry, rollback, external settlement replay and printer failure using isolated test infrastructure. Verify historical invoice and currency snapshots remain unchanged.

## 04F.9 — Decisions and dependencies

Proposed defaults: online-first checkout, identified customers for credit, fully settled walk-in sales, oldest-due allocation, no negative stock, direct sales before quotations/orders. Pending: credit exposure formula, default terms, approval thresholds, price precedence, keyboard mapping, held-cart reservation, site balances, external payment methods and fiscal submission policy.

Dependencies: 04A permissions/entitlements; 04B pricing/units; 04C stock; 04D financial rules; 04G returns/invoices; 04H payments/accounting; 04I alerts; 04J fiscal rules. M0 and approved technical design precede implementation. Draft only; no implementation authorization.

## 04F.10 — Reference reconciliation (28 November 2026)

Preserve full-screen two-pane POS, product tiles, stock badges, searchable customer selector, quick add, barcode focus, inclusive/exclusive tax, custom fields, draft tabs, action menu, quotation and clone options, language/fullscreen controls and payment modal. Reference negative stock badge is display evidence only. Pay Later meaning is not proven: proposed hold when goods not released, explicit credit when released. Single Print cannot silently post or imply fiscal acceptance. Quotations/orders phased; no reservation until approved.

See [reference index](../references/module-06/README.md). Screenshot observations are limited to visible controls and labels; underlying behavior is proposed.

| Reference | Visible capability | Ownership | Status |
|---|---|---|---|
| gofullpage-app-balansaerp-sale-quotations-addquotation-2026-11-28-15_44_39.png | Quotation form: customer/date/expiry/reference, retail/wholesale, inclusive/exclusive tax, advanced filter, custom fields, line item/unit/qty/price/discount/tax/total, notes/attachments, bill discount/tax/charges/net total | Primary | Target; not tested |
| Screenshot (523).png | Customer categories: code, name, created date, status, add/edit/archive | Primary | Target; not tested |
| Screenshot (524).png | Customers: code/name/mobile/address/date/status, template download/import, search/filter | Primary | Target; not tested |
| Screenshot (525).png | Customer form: account, category, name, mobile/phone, national ID, NTN, email, address/city/state/country/postal code, latitude/longitude, credit limit, status, tax registration, attachments, custom fields | Primary | Target; not tested |
| Screenshot (526).png | Quotations list: code/customer/net total/date/status, add/search/filter | Primary | Target; not tested |
| Screenshot (527).png | Sales orders: selection, code/customer/net total/date/status, print options/search/filter | Primary | Target; not tested |
| Screenshot (528).png | Sales invoices: selection, code/customer/net total/due amount/date/status, print options and row actions | Cross-reference | Target; not tested |
| Screenshot (529).png | Customer payment: customer, current balance, remaining amount, paid amount, auto allocation, narration, account | Primary | Target; not tested |
| Screenshot (530).png | Customer settlements list: code/customer/date/total/status/view | Primary | Target; not tested |
| Screenshot (531).png | Settlement form: date, auto settlement, receivable and received tables, total/adjusted/balance/allocate, due dates | Primary | Target; not tested |
| Screenshot (559).png | POS: product tiles/stock badges/search/filter/add, cart UOM/qty/price/discount/tax/total, customer, barcode, inclusive/exclusive, custom fields, bill discount/tax/charges, single print/payment, language/fullscreen | Primary | Target; not tested |
| Screenshot (560).png | POS quick add customer control | Primary | Target; not tested |
| Screenshot (561).png | POS searchable customer dropdown | Primary | Target; not tested |
| Screenshot (562).png | POS actions: save draft, save quotation, quotations, clone orders, POS return | Primary | Target; not tested |
| Screenshot (563).png | Multiple draft tabs and new order | Primary | Target; not tested |
| Screenshot (564).png | Cash payment modal: cash/credit/card, tendered, change, comments, pay later F2/pay F9/pay and print F8 | Primary | Target; not tested |
| Screenshot (565).png | Credit modal: paid amount, outstanding balance, due amount, comments and payment actions | Primary | Target; not tested |
| Screenshot (566).png | POS summary: selection, code/customer/date/total/due/status, print options | Primary | Target; not tested |
| Screenshot (568).png | Awaiting POS payment: code/customer/date/paid amount/payment type, row actions | Primary | Target; not tested |
| Screenshot (573).png | Report catalogue: favourites; Sales, Purchases, Business Overview, Chart of Accounts, Inventory groups; named reports below | Cross-reference | Target; not tested |

## 04F.11 — Target feature register

| ID | Feature | Release intent | Acceptance |
|---|---|---|---|
| M06-F01 | Customer category | Initial candidate; approval required | Referenced history preserved |
| M06-F02 | Customer profile and quick add | Initial candidate; approval required | Cashier cannot self-grant credit |
| M06-F03 | Customer import | Initial candidate; approval required | Ambiguous phone match not auto-merged |
| M06-F04 | Product search | Initial candidate; approval required | Leading zeros retained; negative badge not permission to oversell |
| M06-F05 | Draft cart | Initial candidate; approval required | Multiple tabs independent; no reservation initially |
| M06-F06 | Quotation | Phased / policy gated | Expired quote requires revalidation |
| M06-F07 | Sales order / clone | Phased / policy gated | Clone never duplicates payment or invoice |
| M06-F08 | Checkout preview | Initial candidate; approval required | Stale price requires reconfirmation |
| M06-F09 | Cash checkout | Phased / policy gated | 50 tendered 100 yields 50 change |
| M06-F10 | Credit / partial / split checkout | Initial candidate; approval required | Concurrent credit checks cannot exceed limit |
| M06-F11 | Pay later / awaiting payment | Initial candidate; approval required | No hidden walk-in credit; status distinct |
| M06-F12 | External card payment | Initial candidate; approval required | Ambiguous response does not duplicate checkout |
| M06-F13 | Customer payment | Initial candidate; approval required | Later collection not new sale |
| M06-F14 | Customer settlement | Initial candidate; approval required | No duplicate cash |
| M06-F15 | POS summary and statements | Initial candidate; approval required | Due amount reconciles AR |
| M06-F16 | Keyboard and print | Initial candidate; approval required | F10 payment, F2 hold, F9 pay, F8 pay/print proposed; scanner no accidental checkout |

All earlier requirements remain in force except explicit clarifications above. Initial candidates are not approved implementation scope. One operational branch, tenant isolation and package checks apply. No code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-06 reference index](../references/module-06/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
