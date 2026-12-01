# Payments, expenses & accounting

DOCUMENT 04H / VERSION 1.1 / Draft for owner review

## 04H.1 — Scope and baseline

References: Master Product Requirements v2.3, MPR-12–15, 17–19; 04A, 04D–04G. Existing Cash/Card/Other recording is source-audited, not runtime-certified. Extend payments with accounts, vouchers, allocations, expenses and reconciliation; retain existing transaction history. Full accounting screens are proposed expansion, dependent on the approved 04D posting foundation.

## 04H.2 — Cash and bank accounts

Authorized administrators configure account name, type, currency, opening balance, effective date, status and access. Use tenant base currency initially; foreign-currency accounts require separate approved design. Support cash counters, petty cash, bank and clearing accounts. Opening balances require source evidence and approval; archive accounts without losing history. Display recorded balances separately from externally confirmed balances.

Transfers, deposits and withdrawals require source and destination, amount, reference, actor and date. A cash-to-bank transfer of 100,000 reduces cash and increases bank by the same amount; it is not revenue or expense. External transfers may remain pending in clearing until confirmed; fees are separate expense postings.

## 04H.3 — Payments, allocations and vouchers

Record incoming and outgoing payments with party, actual payer/payee, recording employee, method, account, amount, currency, business date, UTC timestamp, reference, notes and settlement status. Support full, partial, split and multi-invoice allocations; unapplied amounts remain advances. Use approved 04D allocation rules; prevent over-allocation, cross-party settlement and duplicate posting. Customer and supplier balances derive from obligations and allocations.

Receipt and payment vouchers represent the same underlying payment, not another money movement. Transfer vouchers represent account transfers; journal vouchers represent authorized balanced accounting entries. Provide unique numbering, print/PDF, search and linked reversals. Pending external payments are not confirmed cash; reconcile failures and duplicate callbacks. Never store card credentials.

## 04H.4 — Expenses

Configure expense categories and account mappings. Record amount, tax where applicable, date, payee, description, supporting receipt, payment account or payable, recorder and approval. Support draft, submitted, approved, posted and reversed states; only posted entries affect accounts. Paid expenses reduce funds; unpaid expenses create obligations. Supplier settlements, inventory purchases and owner withdrawals are not automatically expenses. Recurring expenses and validated bulk import are proposed advanced features.

## 04H.5 — Cash register and shift reconciliation

Open a register shift with counted opening cash and assigned cashier; record sales receipts, collections, refunds, expenses, deposits, withdrawals and transfers by account and shift. Closing requires actual cash count, expected balance, variance, notes and authorized review. Support handover and shift history; prevent overlapping assignments under approved policy.

Example (PKR): opening cash 20,000 + cash sales 80,000 + old credit collected 15,000 − refunds 5,000 − expenses 3,000 − bank deposit 40,000 = expected cash 67,000. Actual cash 65,000 gives shortage 2,000. Record discrepancy without silently changing the ledger; authorized adjustment requires a reason and linked journal. Card and bank receipts are excluded from physical cash count.

## 04H.6 — Accounting and financial periods

Subject to approval of 04D, maintain tenant-specific chart of accounts, balanced journals, general ledger and AR/AP control accounts. Account types include assets, liabilities, equity, income and expenses. Use approved mappings for inventory, COGS, tax, advances and clearing. Manual journals require balanced debits and credits, source, reason and permission; restrict direct postings to control accounts to preserve subledger reconciliation.

Configure financial year and periods. Close only after reconciliation and authorized review; block ordinary backdated postings into closed periods. Reopening requires explicit approval and audit. Corrections use linked reversals or approved current-period adjustments. Preserve original posting dates, currency and historical records.

## 04H.7 — Reports and reconciliation

Provide account statements, cash register summaries, expense breakdowns, receipt/payment history, trial balance, general ledger, profit and loss, balance sheet and cash flow subject to complete approved accounting coverage. Filter by business date, account, party, employee and branch where enabled; drill down to source and export with permission.

Reconcile cash counts, bank statements, external settlement records, AR/AP subledgers, inventory valuation and balanced journals. Show unmatched items and discrepancies with resolution history. Gross profit uses net sales less COGS; net profit requires complete expense and other income recognition. Do not label incomplete accounting reports as statutory statements.

## 04H.8 — Controls and acceptance criteria

- Enforce active tenant membership, package entitlements and named backend permissions for account access, payments, expenses, journals, approvals and exports. Restrict sensitive balances and profit data.

- Use exact decimals, tenant currency snapshots, durable idempotency and atomic local postings. Lock affected balances and allocations; external calls stay outside database transactions. Preserve actor, approver, source and reversal links.

- Verify a receipt allocated across two invoices reduces AR without increasing sales; supplier payment reduces AP without creating expense. Repeated voucher generation must not post again.

- Verify transfer conservation, pending external settlement, callback replay, split payments, advance allocation, reversal and concurrent over-allocation rejection.

- Verify shift example yields expected 67,000 and shortage 2,000; card receipts excluded. Verify expense approval, unpaid expense, cash handover and controlled discrepancy resolution.

- Verify balanced journals, trial balance, AR/AP and inventory reconciliation; reject unbalanced entries, closed-period edits and cross-tenant access. Test rollback on injected failure and historical currency preservation using isolated PostgreSQL.

## 04H.9 — Decisions and dependencies

Proposed first operational release: cash/bank accounts, incoming/outgoing payments, vouchers, expenses, shifts and reconciliation, with approved double-entry foundation. Advanced accounting screens, recurring expenses, automated bank feeds and statutory reporting may follow. Pending owner/accountant decisions: chart and mappings, cash handover rules, expense approval thresholds, period close/reopen, opening balances, tax recognition, bank reconciliation process and financial statement scope.

Dependencies: 04A configuration, permissions and entitlements; 04D financial rules; 04E supplier AP; 04F customer AR; 04G returns; 04I reporting; 04J fiscal requirements. M0 testing and approved technical design precede implementation. Draft only; no implementation authorization. Subscription entitlements were incorporated in Master v2.2 and are retained in successor v2.3; detailed policies and implementation approval remain pending.

## 04H.10 — Reference reconciliation (28 November 2026)

Keep Accounts and Expenses navigation. Cash/Bank tabs, voucher source links, print and ledger modal, account type tabs, custom codes, default mapping, financial-year active/default flags, expense pending/posted status, template import and category setup are explicit. Opening balance form creates journal; posted records cannot be deleted. Cheque details are optional method-specific fields; clearance policy pending.

See [reference index](../references/module-08/README.md). Screenshot observations are limited to visible controls and labels; underlying behavior is proposed.

| Reference | Visible capability | Ownership | Status |
|---|---|---|---|
| Screenshot (529).png | Customer payment: customer, current balance, remaining amount, paid amount, auto allocation, narration, account | Cross-reference | Target; not tested |
| Screenshot (532).png | Customer refunds list: code/date/customer/total/balance/status | Cross-reference | Target; not tested |
| Screenshot (533).png | Refund form: customer/date/reference, account/document/amount rows, notes, total, settlement section | Cross-reference | Target; not tested |
| gofullpage-app-balansaerp-purchase-vendorrefund-addvendorrefund-2026-11-28-15_49_37.png | Vendor refund form: vendor/date/reference, account/document/amount rows, notes/total/settlement | Cross-reference | Target; not tested |
| Screenshot (541).png | Vendor payment: current/remaining balance, paid amount, auto allocation, narration, account | Cross-reference | Target; not tested |
| Screenshot (545).png | Vendor refunds list: number/date/vendor/reference/total/unadjusted/status | Cross-reference | Target; not tested |
| gofullpage-app-balansaerp-account-journalvoucher-addjournalvoucher-2026-11-28-16_28_16.png | Journal form: number/date/reference, account/narration/debit/credit rows, totals, add item, narration/create | Primary | Target; not tested |
| Screenshot (546).png | Cash receive vouchers: cash/bank tabs, code/date/customer/type/reference/transaction code/total, add/search/filter | Primary | Target; not tested |
| Screenshot (547).png | Receive voucher form: number/date/type/amount/cheque number/date/reference/narration | Primary | Target; not tested |
| Screenshot (548).png | Printable receipt voucher: company/party identity, source invoice, status, cheque, account code/name/narration/debit/credit | Primary | Target; not tested |
| Screenshot (549).png | Ledger entries modal: date/name/reference/narration/debit/credit | Primary | Target; not tested |
| Screenshot (550).png | Payment vouchers: cash/bank tabs, vendor/type/reference/source/total, add/search/filter | Primary | Target; not tested |
| Screenshot (551).png | Journal vouchers: code/date/type/reference/narration/total, add/search/filter | Primary | Target; not tested |
| Screenshot (552).png | Chart of accounts: asset/liability/equity/income/expense tabs, code/name/system name/default mapping/balance | Primary | Target; not tested |
| Screenshot (553).png | Add account: type/code/custom code/name/opening balance/default mapping/description | Primary | Target; not tested |
| Screenshot (554).png | Edit account: opening balance correction via journal entry | Primary | Target; not tested |
| Screenshot (555).png | Financial year book: code/name/start/end/active/default status/add/edit | Primary | Target; not tested |
| Screenshot (556).png | Expenses: selection, code/category/description/expense and created dates/amount/status, template/import, row actions | Primary | Target; not tested |
| Screenshot (557).png | Expense form: category/expense account/amount/date/description/payment account | Primary | Target; not tested |
| Screenshot (558).png | Expense categories: code/name/date/status/add/edit/archive | Primary | Target; not tested |
| Screenshot (564).png | Cash payment modal: cash/credit/card, tendered, change, comments, pay later F2/pay F9/pay and print F8 | Cross-reference | Target; not tested |
| Screenshot (573).png | Report catalogue: favourites; Sales, Purchases, Business Overview, Chart of Accounts, Inventory groups; named reports below | Cross-reference | Target; not tested |

## 04H.11 — Target feature register

| ID | Feature | Release intent | Acceptance |
|---|---|---|---|
| M08-F01 | Cash/bank accounts | Initial candidate; approval required | Referenced account cannot delete |
| M08-F02 | Receive voucher | Initial candidate; approval required | POS receipt reprint no new cash |
| M08-F03 | Payment voucher | Initial candidate; approval required | Supplier payment not expense |
| M08-F04 | Voucher print and ledger modal | Initial candidate; approval required | Debit equals credit |
| M08-F05 | Journal voucher | Phased / policy gated | Reject unbalanced or direct AR bypass |
| M08-F06 | Opening account balance | Initial candidate; approval required | Existing opening corrected via journal |
| M08-F07 | Financial year | Initial candidate; approval required | Closed period posting rejected |
| M08-F08 | Expense category | Initial candidate; approval required | Referenced expenses retained |
| M08-F09 | Expense draft/post | Initial candidate; approval required | Pending expense no cash effect |
| M08-F10 | Expense import | Initial candidate; approval required | No silent mass posting |
| M08-F11 | Cash/bank transfer | Initial candidate; approval required | No income or expense |
| M08-F12 | Shift open/close | Initial candidate; approval required | Prior collection included; card excluded from cash |
| M08-F13 | Bank reconciliation | Phased / policy gated | Duplicate bank match rejected |
| M08-F14 | Financial statements | Phased / policy gated | Trial balance ties to journal totals |

All earlier requirements remain in force except explicit clarifications above. Initial candidates are not approved implementation scope. One operational branch, tenant isolation and package checks apply. No code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Corrected stale subscription-incorporation statement (D02). Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-08 reference index](../references/module-08/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
