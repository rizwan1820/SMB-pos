# Invoices, returns & refunds

DOCUMENT 04G / VERSION 1.1 / Draft for owner review

## 04G.1 — Scope and baseline

References: Master Product Requirements v2.3, MPR-11, 12, 17–19; 04A, 04C, 04D and 04F. Retain invoice search, PDF and linked full/partial returns. Extend historical snapshots, multi-invoice returns, direct returns and controlled settlement. Existing features are source-audited, not runtime-certified.

## 04G.2 — Invoice lifecycle and search

Generate a unique tenant-scoped invoice number at posting using a concurrency-safe sequence. Preserve business and customer identity, product/variant, unit conversion, quantity, price, discounts, taxes, currency and cost snapshots. Show payment and return status separately. Support authorized search by invoice number, customer, phone, product, SKU, barcode, date, cashier, payment method/status and site/project; combine filters and paginate results.

Provide thermal and standard print layouts, PDF and authorized sharing. Reprints use historical snapshots; printing or delivery failure cannot create another sale. Drafts may be edited; posted invoices require linked cancellation, reversal or credit note under approved rules. Preserve all history and fiscal references.

## 04G.3 — Linked and multi-invoice returns

Select customer, search and select one or several completed invoices belonging to the same tenant and customer. List all purchased lines with invoice reference, original unit, price, discount/tax allocation, prior returns and remaining eligible quantity. Enter return quantities, reason and condition per line. Preview value, disposition and settlement before confirmation. Preserve each source line even when the SKU repeats at different prices.

Example: Ali selects invoices 2, 4 and 5. One tap from invoice 2 at 1,500, one tap from invoice 4 at 1,650 and one paint bucket from invoice 5 at 4,200 total 7,350 PKR before any additional tax/discount calculation. Generate one consolidated return document with separate source-line allocations. Fiscal credit notes may require separate documents per source invoice; verify in 04J.

## 04G.4 — Return quantity and value controls

Calculate eligible quantity as original sold quantity less all posted non-reversed returns, using original unit conversion. Lock source lines and recheck cumulative eligibility at posting; reject over-return, duplicate retries, wrong customer, tenant or incompatible currency. Calculate value from original net prices, allocated discounts and taxes, not current catalogue prices. Apply approved rounding and final-return residual rules. Preserve original cost basis for inventory/COGS reversal under 04D.

## 04G.5 — Direct returns and disposition

When the original invoice cannot be identified, allow authorized multi-product stock-only return with optional customer/reference, quantity, unit, reason, condition, evidence and approved valuation. No automatic refund, sales reversal or AR credit. Search for possible original invoices first; require review and approval under policy. If later matched, link the original direct return and reconcile quantity and value without restocking twice; ambiguous matches require manual review. Any financial correction is a separate authorized posting.

Classify each returned line as saleable, damaged, quarantined or rejected. Saleable goods increase available stock; damaged/quarantined goods remain unavailable for sale; rejected goods do not increase stock. Supplier return or disposal is a separate linked outbound movement. Record employee, time, source and reason; never overwrite stock quantities.

## 04G.6 — Refund and credit settlement

Separate physical acceptance, sales credit and money settlement. For linked returns, reduce eligible outstanding receivables by approved credit allocation; any remaining customer credit may be refunded or held as an identifiable advance/store credit according to policy. Example: return value 7,350, eligible unpaid balance 5,000: apply 5,000 to AR and record 2,350 customer credit or approved refund. Never refund and credit the same amount twice.

Record refund method, amount, currency, account, recipient, recorder, reference, reason and approval. Support partial and pending refunds; external refunds use durable reconciliation and confirmed status, not assumed success. No card credentials stored. Generate credit note and refund receipt as applicable; vouchers represent existing postings, not duplicate payments.

## 04G.7 — Posting and permissions

Check active tenant membership, package entitlement and named permissions for invoice view, export, return, refund and reversal. Sensitive actions require transaction-bound approval with requester, approver and reason. Atomically post local return, stock movements, credit allocations and journal effects; use durable idempotency and consistent locking. External calls occur outside the database transaction. Preserve audit history and recover ambiguous outcomes by original operation ID. No offline posting until approved.

## 04G.8 — Acceptance criteria

- Find invoices using combined customer, product, date and payment filters; verify historical PDF after changes to business identity, prices and currency settings.

- Return lines from invoices 2, 4 and 5 with different original prices for the same SKU; verify original discount, tax, unit and cost snapshots and consolidated document.

- Test prior partial returns, final rounding residual, concurrent returns, over-return rejection and duplicate submission; reject cross-tenant and cross-customer references.

- Verify saleable, damaged, quarantined and rejected dispositions; direct stock-only return creates no automatic financial credit. Later source matching must not restock twice.

- Verify paid, unpaid and partially paid invoice returns; AR credit, refund and advance reconcile without double settlement. Test external refund failure/replay, rollback and printer failure.

- Verify permissions, approval expiry, audit trail, archived products and closed-period restrictions. Use isolated PostgreSQL and regression evidence before release.

## 04G.9 — Decisions and dependencies

Confirmed direction: multi-invoice customer returns with original selling prices and stock adjustment; retain linked and direct returns. Proposed defaults: direct returns are stock-only, no automatic refund; separate disposition and financial settlement; immutable invoice snapshots and linked corrections. Pending: direct-return valuation, return eligibility window, refund/credit allocation policy, approval thresholds, cancellation rules, tax rounding, fiscal credit-note mapping and document numbering.

Dependencies: 04A permissions and entitlements; 04B products/units; 04C stock ledger; 04D financial rules; 04F sales and AR; 04H payments/accounting; 04I notifications; 04J fiscal rules. M0 and approved technical design precede implementation. Draft only; no implementation authorization.

## 04G.10 — Reference reconciliation (28 November 2026)

Use separate Sales Return and POS Return navigation views over one service. Reference return type, line active checkbox, deduction, transaction type and settlement accordion are supported; deduction limits/tax effect require policy. Multi-invoice return extends single-invoice reference. Refund form supports multiple account/document rows only when linked to eligible credit and actual settlement. Posted delete icons are replaced with controlled corrections.

See [reference index](../references/module-07/README.md). Screenshot observations are limited to visible controls and labels; underlying behavior is proposed.

| Reference | Visible capability | Ownership | Status |
|---|---|---|---|
| gofullpage-app-balansaerp-sale-salereturns-addsalereturn-new-2026-11-28-15_45_47.png | Sale return form: source invoice/customer/date/reference, custom fields, item/UOM/sold qty/price/return qty/deduction/subtotal/disposition, reason/totals/transaction type/settlement | Primary | Target; not tested |
| Screenshot (527).png | Sales orders: selection, code/customer/net total/date/status, print options/search/filter | Cross-reference | Target; not tested |
| Screenshot (528).png | Sales invoices: selection, code/customer/net total/due amount/date/status, print options and row actions | Primary | Target; not tested |
| Screenshot (532).png | Customer refunds list: code/date/customer/total/balance/status | Primary | Target; not tested |
| Screenshot (533).png | Refund form: customer/date/reference, account/document/amount rows, notes, total, settlement section | Primary | Target; not tested |
| Screenshot (534).png | Sale returns list: code/customer/reference/net total/balance/reason/date/status | Primary | Target; not tested |
| gofullpage-app-balansaerp-poss-pointofsalereturn-addposreturn-2026-11-28-16_31_15.png | Full POS return form: source invoice, return type/date/reference, customer, custom fields, line quantities/deduction/disposition, reason/totals/transaction type/settlement | Primary | Target; not tested |
| Screenshot (559).png | POS: product tiles/stock badges/search/filter/add, cart UOM/qty/price/discount/tax/total, customer, barcode, inclusive/exclusive, custom fields, bill discount/tax/charges, single print/payment, language/fullscreen | Cross-reference | Target; not tested |
| Screenshot (562).png | POS actions: save draft, save quotation, quotations, clone orders, POS return | Cross-reference | Target; not tested |
| Screenshot (566).png | POS summary: selection, code/customer/date/total/due/status, print options | Cross-reference | Target; not tested |
| Screenshot (567).png | Sale invoice print: company identity, order details, invoice-to, line quantity/price/discount/tax/amount | Primary | Target; not tested |
| Screenshot (569).png | POS returns list: code/customer/reference/net total/balance/reason/date/status, add/view/print | Primary | Target; not tested |
| Screenshot (570).png | POS return: type/date/reference/number, searchable source invoice, custom fields | Primary | Target; not tested |
| Screenshot (571).png | Source invoice loads customer/order date and line UOM/sold qty/original price/return qty/deduction/subtotal/disposition/active selection | Primary | Target; not tested |
| Screenshot (572).png | Return reason, deduction/total/bill discount/bill tax/net total/transaction type/settlement/save | Primary | Target; not tested |
| Screenshot (573).png | Report catalogue: favourites; Sales, Purchases, Business Overview, Chart of Accounts, Inventory groups; named reports below | Cross-reference | Target; not tested |

## 04G.11 — Target feature register

| ID | Feature | Release intent | Acceptance |
|---|---|---|---|
| M07-F01 | Invoice search | Initial candidate; approval required | Cross-tenant invoice not returned |
| M07-F02 | Invoice print and export | Initial candidate; approval required | Historical reprint unchanged |
| M07-F03 | Select source invoices | Initial candidate; approval required | Different prices remain distinct |
| M07-F04 | Linked return draft | Initial candidate; approval required | No stock or refund yet |
| M07-F05 | Multi-invoice return | Initial candidate; approval required | Ali selects bills 2,4,5; no merged price |
| M07-F06 | Direct stock-only return | Initial candidate; approval required | No automatic refund/AR/fiscal credit |
| M07-F07 | Match direct return later | Initial candidate; approval required | Retry no duplicate movement |
| M07-F08 | Return disposition | Initial candidate; approval required | Damaged item not saleable |
| M07-F09 | Apply customer credit | Initial candidate; approval required | Unpaid return reduces AR only once |
| M07-F10 | Customer refund | Initial candidate; approval required | No duplicate refund or credit allocation |
| M07-F11 | Reverse/correct return | Initial candidate; approval required | No deletion of posted return |
| M07-F12 | Return lists and settlement detail | Initial candidate; approval required | POS and sales do not double count |

All earlier requirements remain in force except explicit clarifications above. Initial candidates are not approved implementation scope. One operational branch, tenant isolation and package checks apply. No code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-07 reference index](../references/module-07/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
