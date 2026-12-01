# Financial transaction foundation

DOCUMENT 04D / VERSION 1.1 / Draft for owner review

## 04D.1 — Scope and baseline

References: Master Product Requirements v2.3, MPR-02, 08–15, 17–19; 04A–04C. Existing cash/card/other payment records and atomic checkout are source-audited, not runtime-certified. Extend the existing application; do not replace historical records. Establish shared financial posting, allocation, costing and reconciliation rules before credit workflows. Full accounting screens and statements follow 04H.

## 04D.2 — Currency, precision and document totals

Use tenant-configured base currency, locale and timezone consistently in all screens, reports, documents and exports. Store currency and applicable policy snapshots on posted records. Never silently relabel historical amounts. Currency changes after posting and foreign-currency transactions require a separately approved migration or multi-currency design.

Use exact decimal arithmetic, validated quantity and money precision, server-authoritative prices and totals. Proposed calculation: quantity × unit price, less allocated discounts, plus applicable exclusive tax (or extract inclusive tax). Allocate document discounts and rounding residuals deterministically to lines; preserve original tax, discount and unit snapshots. Reject unsupported precision and unauthorized overrides. Final rounding, tax order and currency-specific scale require approval.

## 04D.3 — Obligations, payments and allocations

Keep invoice obligations, actual receipts/disbursements, allocations and credit adjustments distinct. A sale creates revenue and a receivable; immediate payment settles the receivable. A purchase creates an obligation independently of its physical receipt. Payment against an existing invoice is not new revenue or expense. Support cash, bank and configured methods; split payments and partial settlement.

Example: invoice 50,000, payment 20,000, outstanding 30,000. A later payment of 10,000 reduces outstanding to 20,000 without increasing sales. Allow one payment to settle multiple invoices for the same tenant and party; record allocation amounts explicitly. Proposed default oldest due first, with authorized manual allocation. Prevent over-allocation and duplicate settlement; unapplied amounts remain separately identifiable advances, not negative invoices.

Outstanding = posted obligation − applied payments − applied credits + linked reversals, with signed corrections according to document type. Show open invoices, due dates, overdue amounts, advances and account statements. Credit-limit checks use current committed exposure under the approved policy; concurrent sales/purchases must not bypass limits. Opening balances require effective date, source and approval; reconcile before go-live.

## 04D.4 — Posting and accounting foundation

Proposed foundation: balanced double-entry posting from the outset, even if the full accounting interface is delivered later. Use tenant-specific account mappings for cash/bank, receivables, payables, inventory, sales, tax, cost of goods sold, expenses, advances and clearing accounts. Every posted journal balances in base currency; subledgers reconcile to control accounts. Accountant approval of mappings and recognition rules is required.

Illustration (no tax): sale 50,000, cost 30,000, cash 20,000. Debit cash 20,000 and receivable 30,000; credit sales 50,000. Debit cost of goods sold 30,000; credit inventory 30,000. Later collection debits cash and credits receivable. Gross profit is 20,000, not cash received. Purchase receipt/invoice timing may require a goods-received clearing account; avoid duplicate inventory or liability posting.

Transfers between cash and bank accounts do not create income or expense. Expenses are distinct from supplier settlements and inventory purchases. Preserve effective business date, UTC recording time, actor, source document/line, account, amount, currency and reason. Drafts have no financial effect; posted records are immutable. Corrections use authorized linked reversals or credit/debit documents; closed periods require approved correction policy.

## 04D.5 — Inventory cost and profit

Recommend perpetual moving weighted average for initial retail/wholesale scope, subject to accountant and owner approval; FIFO is an alternative, not a simultaneous default. Example: 100 units at 100 plus 50 at 130 yields average cost 110; sale of 10 yields COGS 1,100 and remaining value 15,400. Use actual approved acquisition costs and approved landed-cost allocations, not catalogue reference prices.

Snapshot cost at sale; linked returns reverse original attributable COGS according to disposition and approved costing rules. Damaged stock, write-downs, direct returns without source cost, supplier credits, late invoices and backdated receipts require explicit valuation policies. Do not automatically treat damaged goods as saleable or restore full value. Include archived stock in valuation.

Net sales = sales less sales returns and discounts, excluding collected tax; gross profit = net sales less net COGS. Net profit requires complete expense and other income/expense recognition; label incomplete reports accordingly. Report cash flow separately. Reconcile stock valuation, COGS, subledgers and journal balances.

## 04D.6 — Returns and external settlements

Single- and multi-invoice returns retain original line prices, discounts, tax, currency and cumulative quantity limits. Allocate approved credit to outstanding invoices or explicitly issue refund/advance under policy; never both for the same value. Direct stock-only returns do not automatically create money movements. Supplier returns and credits follow 04E.

Record payer/payee, recording employee, account, method, reference, date, amount and settlement status. External card/bank integrations use pending/confirmed/failed/reversed states and reconciliation; never store card credentials. Vouchers represent existing postings, not duplicate payments.

## 04D.7 — Integrity, security and recovery

Enforce tenant membership, package entitlements and named backend permissions. Restrict cost, profit, financial corrections and account exports. Require transaction-bound approval for sensitive actions; preserve requester, approver and reason. Use durable unique numbering and idempotency keys scoped by tenant and operation; reject mismatched retries.

Post related local sale, invoice, stock, payment, allocations and journal entries atomically. Lock affected balances and stock consistently; rollback all local effects on failure. External calls occur outside database transactions with durable reconciliation and duplicate-safe callbacks. Printing, notifications and AI never determine posting success. Recover ambiguous outcomes by looking up the original operation, not repeating it blindly.

Provide daily reconciliation of cash/bank movements, outstanding invoices, unapplied advances, inventory value and balanced journals. Record discrepancies for authorized review. Financial periods, closing and reopening rules must be configurable and audited. No deletion of posted history on employee deactivation or subscription downgrade.

## 04D.8 — Acceptance criteria

Verify full cash, credit, partial and split sales; later collections do not inflate revenue. Allocate one payment across two invoices; reject over-allocation, cross-tenant or cross-party references and duplicate retries. Verify advance application, reversal and opening-balance reconciliation.

Test two businesses with different base currencies and rounding rules; historical documents remain unchanged after settings updates. Test inclusive/exclusive tax, discounts and partial-return rounding residuals. Verify multi-invoice returns at different original prices and no duplicate refund or restock.

Verify weighted-average example if approved, historical COGS, archived stock valuation and damaged disposition. Reconcile AR/AP, cash and inventory to balanced journals. Test concurrent credit-limit checks, payment allocation and checkout, rollback on injected failure, external callback replay and recovery after ambiguous response. Reject unauthorized postings and closed-period edits. Evidence requires isolated PostgreSQL and regression tests.

## 04D.9 — Decisions and dependencies

Proposed defaults requiring approval: moving weighted average; balanced journal foundation; oldest-due allocation with manual override; one base currency per business; immutable posting and linked corrections. Pending: accountant-approved chart/mappings, recognition timing, tax and rounding rules, credit exposure formula, advance/refund policy, opening balances, period closure, backdating, landed costs, damage valuation and currency migration.

Dependencies: 04A configuration/permissions/entitlements; 04B prices/units; 04C stock ledger; 04E supplier accounts; 04F sales/customer accounts; 04G returns; 04H accounting/payments; 04I reports; 04J fiscal integration. M0 test infrastructure and approved technical design are prerequisites to implementation. This is a functional draft, not implementation authorization. No existing documents or application code changed.

## 04D.10 — Reference reconciliation (28 November 2026)

Use settlement tables and ledger drill-down as shared UI components. Financial foundation is an internal service, not a second Accounts menu. The reference account selectors must resolve to approved tenant account mappings; auto settlement is an allocation, not a payment. No policy can be inferred from screenshots.

See [reference index](../references/module-04/README.md). Screenshot observations are limited to visible controls and labels; underlying behavior is proposed.

| Reference | Visible capability | Ownership | Status |
|---|---|---|---|
| gofullpage-app-balansaerp-sale-salereturns-addsalereturn-new-2026-11-28-15_45_47.png | Sale return form: source invoice/customer/date/reference, custom fields, item/UOM/sold qty/price/return qty/deduction/subtotal/disposition, reason/totals/transaction type/settlement | Cross-reference | Target; not tested |
| Screenshot (529).png | Customer payment: customer, current balance, remaining amount, paid amount, auto allocation, narration, account | Cross-reference | Target; not tested |
| Screenshot (530).png | Customer settlements list: code/customer/date/total/status/view | Cross-reference | Target; not tested |
| Screenshot (531).png | Settlement form: date, auto settlement, receivable and received tables, total/adjusted/balance/allocate, due dates | Cross-reference | Target; not tested |
| Screenshot (533).png | Refund form: customer/date/reference, account/document/amount rows, notes, total, settlement section | Cross-reference | Target; not tested |
| gofullpage-app-balansaerp-purchase-purchaseorders-addpurchaseorder-2026-11-28-15_48_24.png | Purchase form: vendor/outstanding/date/due date/direct-to-stock type/tax mode/advanced filter/custom fields, lines/UOM/qty/price/discount/tax, notes/attachments, tax and discount accounts, bill discount/tax/freight/net total | Cross-reference | Target; not tested |
| gofullpage-app-balansaerp-purchase-settlements-addsettlement-2026-11-28-15_49_16.png | Vendor settlement form: date, auto settlement, payable and paid tables, due dates/total/adjusted/balance/allocation, note | Cross-reference | Target; not tested |
| gofullpage-app-balansaerp-purchase-vendorrefund-addvendorrefund-2026-11-28-15_49_37.png | Vendor refund form: vendor/date/reference, account/document/amount rows, notes/total/settlement | Cross-reference | Target; not tested |
| Screenshot (540).png | Purchase return form: number/type/vendor/PO date/return date, custom fields, source items, settlement | Cross-reference | Target; not tested |
| Screenshot (541).png | Vendor payment: current/remaining balance, paid amount, auto allocation, narration, account | Cross-reference | Target; not tested |
| Screenshot (544).png | Vendor settlements list: code/vendor/date/total/status | Cross-reference | Target; not tested |
| Screenshot (545).png | Vendor refunds list: number/date/vendor/reference/total/unadjusted/status | Cross-reference | Target; not tested |
| gofullpage-app-balansaerp-account-journalvoucher-addjournalvoucher-2026-11-28-16_28_16.png | Journal form: number/date/reference, account/narration/debit/credit rows, totals, add item, narration/create | Cross-reference | Target; not tested |
| gofullpage-app-balansaerp-poss-pointofsalereturn-addposreturn-2026-11-28-16_31_15.png | Full POS return form: source invoice, return type/date/reference, customer, custom fields, line quantities/deduction/disposition, reason/totals/transaction type/settlement | Cross-reference | Target; not tested |
| Screenshot (546).png | Cash receive vouchers: cash/bank tabs, code/date/customer/type/reference/transaction code/total, add/search/filter | Cross-reference | Target; not tested |
| Screenshot (547).png | Receive voucher form: number/date/type/amount/cheque number/date/reference/narration | Cross-reference | Target; not tested |
| Screenshot (548).png | Printable receipt voucher: company/party identity, source invoice, status, cheque, account code/name/narration/debit/credit | Cross-reference | Target; not tested |
| Screenshot (549).png | Ledger entries modal: date/name/reference/narration/debit/credit | Cross-reference | Target; not tested |
| Screenshot (550).png | Payment vouchers: cash/bank tabs, vendor/type/reference/source/total, add/search/filter | Cross-reference | Target; not tested |
| Screenshot (551).png | Journal vouchers: code/date/type/reference/narration/total, add/search/filter | Cross-reference | Target; not tested |
| Screenshot (552).png | Chart of accounts: asset/liability/equity/income/expense tabs, code/name/system name/default mapping/balance | Cross-reference | Target; not tested |
| Screenshot (553).png | Add account: type/code/custom code/name/opening balance/default mapping/description | Cross-reference | Target; not tested |
| Screenshot (554).png | Edit account: opening balance correction via journal entry | Cross-reference | Target; not tested |
| Screenshot (555).png | Financial year book: code/name/start/end/active/default status/add/edit | Cross-reference | Target; not tested |
| Screenshot (564).png | Cash payment modal: cash/credit/card, tendered, change, comments, pay later F2/pay F9/pay and print F8 | Cross-reference | Target; not tested |
| Screenshot (565).png | Credit modal: paid amount, outstanding balance, due amount, comments and payment actions | Cross-reference | Target; not tested |
| Screenshot (568).png | Awaiting POS payment: code/customer/date/paid amount/payment type, row actions | Cross-reference | Target; not tested |
| Screenshot (572).png | Return reason, deduction/total/bill discount/bill tax/net total/transaction type/settlement/save | Cross-reference | Target; not tested |
| Screenshot (573).png | Report catalogue: favourites; Sales, Purchases, Business Overview, Chart of Accounts, Inventory groups; named reports below | Cross-reference | Target; not tested |

## 04D.11 — Target feature register

| ID | Feature | Release intent | Acceptance |
|---|---|---|---|
| M04-F01 | Calculate totals | Initial candidate; approval required | Inclusive/exclusive and rounding fixtures; stale policy rejected |
| M04-F02 | Post obligation | Phased / policy gated | 50,000 invoice with 20,000 payment leaves 30,000; retry no duplicate |
| M04-F03 | Record payment | Initial candidate; approval required | Later 10,000 collection reduces AR not revenue |
| M04-F04 | Allocate settlement | Initial candidate; approval required | One payment across two invoices; reject cross-party and over-allocation |
| M04-F05 | Apply credit or advance | Initial candidate; approval required | Refund and allocation cannot consume same credit |
| M04-F06 | Post opening balance | Phased / policy gated | Reject repeated opening marker |
| M04-F07 | Calculate inventory cost | Phased / policy gated | 100 at 100 plus 50 at 130 = 110 average if approved |
| M04-F08 | Reverse posting | Initial candidate; approval required | Replay rejected; closed period cannot edit |
| M04-F09 | Reconcile balances | Initial candidate; approval required | AR/AP and inventory tie to control accounts |
| M04-F10 | Recover external payment | Initial candidate; approval required | Timeout after remote acceptance does not double post |

All earlier requirements remain in force except explicit clarifications above. Initial candidates are not approved implementation scope. One operational branch, tenant isolation and package checks apply. No code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-04 reference index](../references/module-04/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
