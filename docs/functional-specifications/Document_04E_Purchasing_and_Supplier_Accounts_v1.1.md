# Purchasing & supplier accounts

DOCUMENT 04E  /  VERSION 1.1  /  Draft for owner review

## 04E.1 — Scope and baseline

References: Master Product Requirements v2.3, MPR-07–08, 12–13, 17–19; 04A–04D. Retain supplier directory and supplier-linked stock receipts. Extend to purchasing, accounts payable (AP), credit agreements and settlements. Existing capabilities are source-audited, not runtime-certified.

Navigation: Supplier Categories, Suppliers, Purchase Orders, Purchase Invoices, Goods Received Notes (GRN), Purchase Returns, Supplier Payments, Settlements, Credit Agreements and Statements. PO and advanced matching are proposed phased capabilities.

## 04E.2 — Supplier profile and agreements

Maintain supplier identity, contacts, category, tax registration where applicable, products, notes, attachments, status, payment terms and agreement history. Show purchases, payments, outstanding obligations, advances, available credit and due dates. Archive without deleting history. Opening balances require authorized dated entries and reconciliation.

Support cash, fixed due-date credit, partial upfront payment, revolving credit, installment arrangements and advances through one ledger. Configure agreement currency, effective dates, limit, repayment frequency, amount, due dates and approval rules; preserve historical terms. No hardcoded supplier names or amounts.

## 04E.3 — Purchase and receipt workflow

Create a direct purchase or optional PO; select supplier, products, units, quantities, agreed costs, taxes, discounts, invoice reference and attachments. Validate totals and duplicate supplier invoice references within tenant/supplier scope. Drafts do not post stock or liabilities. Preserve original line and conversion snapshots.

Record one supplier invoice per delivery as the initial business workflow; allow controlled partial receipts and separate receipt/invoice timing where needed. Compare expected and actual quantities; record accepted, damaged, missing and excess stock, receiver, recorder, verifier and evidence. Resolve or approve discrepancies before posting. Link GRN and invoice; never post stock twice.

Recognize supplier obligations separately from physical receipts using approved accounting rules. Disputed quantities remain visible; do not silently reduce invoice liability. Use linked supplier credits or approved corrections. PO approval, partial receiving, three-way matching and landed costs are proposed extensions.

## 04E.4 — Revolving credit

Available credit = max(0, approved limit − eligible outstanding exposure). At a limit of 1,000,000 and outstanding of 700,000, a purchase of 500,000 requires at least 200,000 upfront and adds 300,000 to credit. A later confirmed payment of 100,000 restores 100,000 of capacity. The limit is outstanding exposure, not annual purchase turnover.

Check exposure atomically before posting new obligations; include pending commitments only under approved policy. Display limit, used/available credit, utilization, expiry and warnings. Require confirmed upfront payment or explicit authorized exception; record agreement, approver and reason. Do not count pending external payments as settled.

## 04E.5 — Installment arrangements

Example: goods worth 500,000, upfront 200,000, payable 300,000; weekly installment 30,000. Ten installments remain if no new purchases or charges occur. New unpaid purchases increase the running balance while repayments continue. Support optional credit cap and agreed schedule.

Track scheduled versus actual payments, next due date, overdue amounts, missed/partial installments and estimated payoff. Preserve schedule revisions and payment allocations. Forecast is conditional, not a guaranteed settlement date. Agree whether additional purchases extend the term or create separate schedules; do not invent interest or fees.

## 04E.6 — Payments, allocations and returns

Record amount, currency, date, method, cash/bank account, reference, payer, recipient, recording employee and notes. Support partial/full settlement, one payment across multiple invoices, unapplied advances and authorized manual allocation; proposed default oldest due first. Prevent over-allocation and duplicate payment. Generate voucher from existing posting, not a second transaction.

Purchase returns reference original receipt/invoice lines, quantities, costs, taxes and disposition. Record goods return note and stock movement; enforce cumulative caps. Supplier credit, refund or replacement is separately tracked and reconciled. Apply credit to liability or record recoverable advance/refund as appropriate; never count both. Posted corrections use linked reversals.

Supplier statement shows opening balance, invoices, credits, payments, allocations, unapplied advances, running balance and closing balance. Provide due-date aging, overdue alerts, filters, export and reconciliation to AP control account. Restrict costs and financial data by permission.

## 04E.7 — Controls and operational reporting

Enforce tenant membership, subscription entitlements and named permissions for supplier setup, purchase entry, receiving, approval, payment and export. Separate requester and approver where required. Audit agreement changes, exceptions, discrepancies, allocations and reversals. Use business currency/timezone; preserve posted snapshots.

Use durable idempotency and database constraints; lock stock and credit exposure consistently. Post related local inventory, obligations, confirmed local payments and journal effects atomically where applicable. External settlement is reconciled outside database transactions. No deletion of posted history.

Management reports: purchases by supplier/product/date, cost history, credit received, payments, outstanding and overdue balances, credit utilization, installment commitments, receiving discrepancies and returns. Alerts must be configurable and duplicate-safe; notification failure cannot undo posting.

## 04E.8 — Acceptance criteria

Verify cash, credit and partial purchases; one delivery/invoice with linked receipt posts stock once. Receive 95 of 100 including three damaged: 92 saleable, three retained damaged/quarantined, five missing; liability remains independently reconciled. Reject duplicate invoice references and retry duplication.

Verify revolving example and capacity restoration after confirmed payment. Concurrent purchases must not exceed limit without approved exception. Verify installment example, new purchases during repayment, missed/partial installments and conditional payoff.

Allocate one payment across invoices; test advances, supplier return credits, refunds and reversals. Reconcile statement, aging, AP control account and stock valuation. Reject cross-tenant/party references, over-allocation, excessive returns, unauthorized actions and stale approvals. Test rollback and external payment replay using isolated PostgreSQL.

## 04E.9 — Decisions and dependencies

Confirmed business examples: revolving outstanding limit, one invoice per delivery, upfront excess payment, ongoing installment balance and receiving accountability. Proposed defaults: oldest-due allocation, optional independent verifier, manual approved exceptions, direct purchasing first. Pending: exposure formula, agreement renewal, schedule recalculation, recognition timing, discrepancy settlement, duplicate-reference exceptions, approval thresholds and PO release scope.

Dependencies: 04A configuration/entitlements; 04B catalogue/units; 04C inventory; 04D financial foundation; 04H payments/accounting; 04I reports/alerts; 04J fiscal rules. M0 and approved technical design precede implementation. Functional draft only; no implementation authorization or changes to existing documents/code.

## 04E.10 — Reference reconciliation (28 November 2026)

Use Vendor terminology in familiar UI or tenant-configurable Supplier label. Add Goods Return Notes and Vendor Refunds explicitly. Direct-to-stock is the initial combined purchase/receipt path; separate PO/GRN and GRTN are linked workflows, not independent stock ledgers. Preserve tax/discount account selectors only for authorized mappings. Freight allocation policy pending.

See [reference index](../references/module-05/README.md). Screenshot observations are limited to visible controls and labels; underlying behavior is proposed.

| Reference | Visible capability | Ownership | Status |
|---|---|---|---|
| gofullpage-app-balansaerp-purchase-purchaseorders-addpurchaseorder-2026-11-28-15_48_24.png | Purchase form: vendor/outstanding/date/due date/direct-to-stock type/tax mode/advanced filter/custom fields, lines/UOM/qty/price/discount/tax, notes/attachments, tax and discount accounts, bill discount/tax/freight/net total | Primary | Target; not tested |
| gofullpage-app-balansaerp-purchase-settlements-addsettlement-2026-11-28-15_49_16.png | Vendor settlement form: date, auto settlement, payable and paid tables, due dates/total/adjusted/balance/allocation, note | Primary | Target; not tested |
| gofullpage-app-balansaerp-purchase-vendorrefund-addvendorrefund-2026-11-28-15_49_37.png | Vendor refund form: vendor/date/reference, account/document/amount rows, notes/total/settlement | Primary | Target; not tested |
| gofullpage-app-balansaerp-purchase-vendors-addvendor-2026-11-28-15_48_10.png | Vendor form: account/category/name/mobile/email/national ID/NTN/address/city/state/country/postal code/coordinates/status/tax registration/attachments/custom fields | Primary | Target; not tested |
| Screenshot (535).png | Vendor category modal: name/status/save | Primary | Target; not tested |
| Screenshot (536).png | Vendors list: code/name/mobile/address/date/status, template/import, search/filter | Primary | Target; not tested |
| Screenshot (537).png | Purchase orders: vendor/total/paid/due/date/type/status/actions | Primary | Target; not tested |
| Screenshot (538).png | Goods received notes list: GRN/PO/date/status, add/search/filter | Primary | Target; not tested |
| Screenshot (539).png | GRN form: generated number, PO, date, save | Primary | Target; not tested |
| Screenshot (540).png | Purchase return form: number/type/vendor/PO date/return date, custom fields, source items, settlement | Primary | Target; not tested |
| Screenshot (541).png | Vendor payment: current/remaining balance, paid amount, auto allocation, narration, account | Primary | Target; not tested |
| Screenshot (542).png | Goods return notes list: GRTN/GRN/date/status | Primary | Target; not tested |
| Screenshot (543).png | GRTN form: number, GRN, date, save | Primary | Target; not tested |
| Screenshot (544).png | Vendor settlements list: code/vendor/date/total/status | Primary | Target; not tested |
| Screenshot (545).png | Vendor refunds list: number/date/vendor/reference/total/unadjusted/status | Primary | Target; not tested |
| Screenshot (573).png | Report catalogue: favourites; Sales, Purchases, Business Overview, Chart of Accounts, Inventory groups; named reports below | Cross-reference | Target; not tested |

## 04E.11 — Target feature register

| ID | Feature | Release intent | Acceptance |
|---|---|---|---|
| M05-F01 | Vendor category | Initial candidate; approval required | Duplicate name rejected |
| M05-F02 | Vendor profile | Initial candidate; approval required | Archive retains purchase history |
| M05-F03 | Vendor import | Initial candidate; approval required | Retry no duplicate suppliers |
| M05-F04 | Credit agreement | Initial candidate; approval required | Limit is outstanding not cumulative turnover |
| M05-F05 | Purchase draft | Initial candidate; approval required | Duplicate invoice ref detected at post |
| M05-F06 | Post direct purchase | Initial candidate; approval required | 700k outstanding +500k purchase at 1m limit requires 200k upfront |
| M05-F07 | Purchase order | Phased / policy gated | PO alone never adds stock |
| M05-F08 | Goods received note | Initial candidate; approval required | 100 expected/95 received/3 damaged =92 saleable |
| M05-F09 | Installment schedule | Initial candidate; approval required | 300k at 30k weekly =10 weeks absent changes |
| M05-F10 | Vendor payment | Initial candidate; approval required | Pending payment does not restore credit |
| M05-F11 | Vendor settlement | Initial candidate; approval required | Reject over-allocation |
| M05-F12 | Goods return note | Initial candidate; approval required | No automatic AP credit |
| M05-F13 | Purchase return credit | Initial candidate; approval required | GRTN plus credit does not remove stock twice |
| M05-F14 | Vendor refund | Initial candidate; approval required | Reject duplicate credit consumption |
| M05-F15 | Supplier statement | Initial candidate; approval required | Tie to AP control account |

All earlier requirements remain in force except explicit clarifications above. Initial candidates are not approved implementation scope. One operational branch, tenant isolation and package checks apply. No code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-05 reference index](../references/module-05/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
