# TS-08 — Payments, expenses & accounting

Version 1.0 | Draft for owner review | 28 November 2026

## 1. Authority and boundaries

Sources: 04H v1.1, Master v2.3 (MPR-12–15,17–19), TS-01–03 and [reference index](../references/module-08/README.md). Keep Accounts and Expenses navigation. Cash/Bank tabs, voucher source links, print and ledger modal, account type tabs, custom codes, default mapping, financial-year active/default flags, expense pending/posted status, template import and category setup are explicit. Opening balance form creates journal; posted records cannot be deleted. Cheque details are optional method-specific fields; clearance policy pending.

Retain existing FastAPI/SQLAlchemy/PostgreSQL and Next.js modular monolith; proposed logical design, not verified against live schema. Document 05 and M0 remain prerequisites. One operational branch. TS-03 owns stock movements; TS-04 owns obligation/payment/allocation/journal posting; TS-05 supplier workflow; TS-06 sales workflow; TS-07 invoice/return eligibility; TS-08 accounting UI; TS-09 read models/outbox; TS-10 fiscal adapter. No duplicate ledgers.

## 2. Logical data model

All entities carry business_id, UUID id, created_at UTC, actor_id where applicable, version for mutable drafts; tenant-consistent composite foreign keys and RLS USING/WITH CHECK; restricted nonowner runtime. Currency and money/quantity NUMERIC precision pending approved policy. No float arithmetic. Index tenant plus source, status/date/id and party/item lookup. Posted rows immutable; corrections append linked reversals. Logical names require migration mapping to existing tables.

| Entity | Additional fields | Constraints |
|---|---|---|
| ACCOUNT | code, custom_code, type, name, parent_id, mapping, status | unique code; protect control accounts |
| FINANCIAL_YEAR | code, start_date, end_date, active, default | no overlapping periods; one default |
| VOUCHER | code, payment_id or journal_id, type, reference, cheque_meta | unique source/type; no duplicate posting |
| EXPENSE_CATEGORY | name, account_id, status | unique name |
| EXPENSE | payee_id or approved snapshot, category_id, expense_account_id, optional payment_account_id, net/tax/gross, date, recognition_state, settlement_state, source_id | unique source/posting kind; paid or unpaid obligation path; accountant-approved mapping/tax |
| SHIFT | actor_id, account_id, opened_at, closed_at, opening_float, counted_cash, state | one open per approved register policy |
| BANK_MATCH | statement_line_id, payment_id, amount, state | unique match leg; cap amounts |

```mermaid
erDiagram
 BUSINESS ||--o{ ACCOUNT : owns
 BUSINESS ||--o{ FINANCIAL_YEAR : owns
 BUSINESS ||--o{ VOUCHER : owns
 BUSINESS ||--o{ EXPENSE_CATEGORY : owns
 BUSINESS ||--o{ EXPENSE : owns
 BUSINESS ||--o{ SHIFT : owns
 BUSINESS ||--o{ BANK_MATCH : owns
 ACCOUNT ||--o{ VOUCHER : referenced_by
 EXPENSE_CATEGORY ||--o{ EXPENSE : classifies
 ACCOUNT ||--o{ EXPENSE : funds
 ACCOUNT ||--o{ SHIFT : tracks
 ACCOUNT ||--o{ BANK_MATCH : reconciles
```

Cardinalities show logical ownership; optional source links and polymorphic references require typed tenant-consistent FKs or explicit link tables, not unchecked strings.

## 3. API conventions and security

All paths below are proposed, not existing routes. Prefix/version to be settled in Document 05. Verified session derives tenant; active membership, named permission and package entitlement checked server-side for every operation. Request schemas reject unknown fields, invalid scale and cross-tenant references. Never trust client totals or actor IDs. Mutating post/confirm operations require durable Idempotency-Key scoped by tenant/operation with canonical request hash and result; mismatched reuse returns 409. Draft updates use expected version. Return 401 unauthenticated, 403 unauthorized, 404 inaccessible resource, 409 conflict, 422 invalid input; no sensitive detail. Lists use bounded cursor pagination. Internal services are not public endpoints. Approval is operation-bound, single-use and invalidated by material changes.

## 4. Feature workflows and contracts

### M08-F01 — Cash/bank accounts

- Contract: `POST /accounts`; permission `account.manage` (proposed).
- Input: type, code, custom code, name, mapping, description.
- Processing: Validate tenant unique code and approved mapping; protect system accounts.
- Result: Account created.
- Acceptance: Referenced account cannot delete.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate tenant unique code and approved mapping /  protect system accounts ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Account created ]
 F --> G[Record audit and return durable result]
```

### M08-F02 — Receive voucher

- Contract: `POST /vouchers/receive`; permission `payment.receive` (proposed).
- Input: type, date, amount, account, cheque no/date, reference, narration, source.
- Processing: If source payment exists return its voucher; otherwise authorized new receipt via TS-04.
- Result: Voucher linked to one payment.
- Acceptance: POS receipt reprint no new cash.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ If source payment exists return its voucher /  otherwise authorized new receipt via TS-04 ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Voucher linked to one payment ]
 F --> G[Record audit and return durable result]
```

### M08-F03 — Payment voucher

- Contract: `POST /vouchers/pay`; permission `payment.disburse` (proposed).
- Input: type, date, account, amount, party, cheque/reference, narration.
- Processing: Validate funds/approval; TS-04 posting.
- Result: Payment voucher.
- Acceptance: Supplier payment not expense.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate funds/approval /  TS-04 posting ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Payment voucher ]
 F --> G[Record audit and return durable result]
```

### M08-F04 — Voucher print and ledger modal

- Contract: `GET /vouchers/{id}`; permission `voucher.view` (proposed).
- Input: format, template.
- Processing: Read source and journal snapshots; restrict financial data.
- Result: Printable voucher and debit/credit drill-down.
- Acceptance: Debit equals credit.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Read source and journal snapshots /  restrict financial data ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Printable voucher and debit/credit drill-down ]
 F --> G[Return scoped data]
```

### M08-F05 — Journal voucher

- Contract: `POST /journals/{id}/post`; permission `journal.post` (proposed).
- Input: date, reference, account/narration/debit/credit rows, approval.
- Processing: Validate one side per row, balanced totals, period and control account policy.
- Result: Posted immutable journal.
- Acceptance: Reject unbalanced or direct AR bypass.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate one side per row, balanced totals, period and control account policy ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Posted immutable journal ]
 F --> G[Record audit and return durable result]
```

### M08-F06 — Opening account balance

- Contract: `POST /accounts/{id}/opening`; permission `account.opening` (proposed).
- Input: amount, date, offset, approval, source.
- Processing: Create approved journal not editable balance field.
- Result: Opening posting.
- Acceptance: Existing opening corrected via journal.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Create approved journal not editable balance field ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Opening posting ]
 F --> G[Record audit and return durable result]
```

### M08-F07 — Financial year

- Contract: `POST /financial-years`; permission `period.manage` (proposed).
- Input: name, start/end, active/default.
- Processing: Reject overlaps; one default per tenant; approved close/reopen.
- Result: Year and period configuration.
- Acceptance: Closed period posting rejected.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Reject overlaps /  one default per tenant /  approved close/reopen ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Year and period configuration ]
 F --> G[Record audit and return durable result]
```

### M08-F08 — Expense category

- Contract: `POST /expense-categories`; permission `expense.manage` (proposed).
- Input: name,status, account mapping.
- Processing: Validate tenant mapping and archive safely.
- Result: Category saved.
- Acceptance: Referenced expenses retained.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate tenant mapping and archive safely ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Category saved ]
 F --> G[Record audit and return durable result]
```

### M08-F09 — Expense draft/post

- Contract: `POST /expenses/{id}/post`; permission `expense.post` (proposed).
- Input: payee, category, expense account, optional payment account for paid path, amount/tax evidence, date, description, approval.
- Processing: Validate accountant-approved classification and unique source; TS-04 recognizes expense once and records either confirmed payment or payable obligation.
- Result: Posted expense with distinct recognition and settlement states.
- Acceptance: Unpaid expense does not reduce cash; later allocation never re-recognizes expense.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate classification and no duplicate source /  TS-04 journal/payment ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Expense posted ]
 F --> G[Record audit and return durable result]
```

### M08-F10 — Expense import

- Contract: `POST /expenses/imports/{id}/confirm`; permission `expense.import` (proposed).
- Input: template, hash, rows, mapping.
- Processing: Preview errors; create drafts; separate posting approval.
- Result: Import history.
- Acceptance: No silent mass posting.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Preview errors /  create drafts /  separate posting approval ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Import history ]
 F --> G[Record audit and return durable result]
```

### M08-F11 — Cash/bank transfer

- Contract: `POST /transfers`; permission `cash.transfer` (proposed).
- Input: source/destination account, amount, date, reference.
- Processing: Lock accounts; validate distinct accounts and authorization.
- Result: Balanced transfer.
- Acceptance: No income or expense.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Lock accounts /  validate distinct accounts and authorization ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Balanced transfer ]
 F --> G[Record audit and return durable result]
```

### M08-F12 — Shift open/close

- Contract: `POST /shifts/{id}/close`; permission `shift.close` (proposed).
- Input: opening float, counted cash, handover, reason.
- Processing: Compute expected cash from confirmed postings; lock shift; record variance.
- Result: Closed shift and approval queue.
- Acceptance: Prior collection included; card excluded from cash.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Compute expected cash from confirmed postings /  lock shift /  record variance ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Closed shift and approval queue ]
 F --> G[Record audit and return durable result]
```

### M08-F13 — Bank reconciliation

- Contract: `POST /bank-reconciliations/{id}/confirm`; permission `bank.reconcile` (proposed).
- Input: statement lines, matched payments, cutoff.
- Processing: Validate unique match and discrepancies; no automatic fabricated posting.
- Result: Reconciliation record; phased.
- Acceptance: Duplicate bank match rejected.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate unique match and discrepancies /  no automatic fabricated posting ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Reconciliation record /  phased ]
 F --> G[Record audit and return durable result]
```

### M08-F14 — Financial statements

- Contract: `GET /accounting/reports`; permission `account.report` (proposed).
- Input: period, account, as_of.
- Processing: Read balanced journals and approved mappings; label incomplete data.
- Result: Trial balance/GL/P&L/balance sheet; phased full UI.
- Acceptance: Trial balance ties to journal totals.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Read balanced journals and approved mappings /  label incomplete data ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Trial balance/GL/P&L/balance sheet /  phased full UI ]
 F --> G[Return scoped data]
```

## 5. Posting / processing sequence

```mermaid
sequenceDiagram
 participant U as Authorized user
 participant A as API
 participant S as Domain service
 participant D as PostgreSQL
 participant W as Async worker
 U->>A: Request with version and operation key where applicable
 A->>S: Verified tenant and permission context
 S->>D: Begin transaction, check key and lock affected rows
 S->>D: Validate current state and write local effects
 alt Validation or posting fails
 D-->>S: Rollback
 S-->>U: Safe error
 else Local success
 S->>D: Commit audit, result and applicable source outbox atomically
 S-->>U: Durable result
 opt External work required
 W->>D: Claim committed intent
 W->>W: External call outside transaction
 W->>D: Record verified outcome or uncertain state
 end
 end
```

Read-only operations use a consistent cutoff without posting or locking unrelated balances. External ambiguity is not a local rollback; reconcile before retry.

## 6. Lifecycle

```mermaid
stateDiagram-v2
 [*] --> Draft
 Draft --> Validated
 Validated --> Draft: material change
 Validated --> Posted: authorized commit
 Draft --> Cancelled
 Posted --> Reversed: linked correction
 Posted --> PendingExternal: if required
 PendingExternal --> Confirmed: verified outcome
 PendingExternal --> Uncertain: ambiguous response
 PendingExternal --> Rejected: verified rejection
 Uncertain --> Confirmed: reconcile
 Uncertain --> PendingExternal: approved retry
```

Generic local lifecycle; read-only features have no posting state. External status is separate from local posting, not a mutation of historical document. Fiscal acceptance, payment confirmation and delivery status are distinct.

## 7. Traceability and test matrix

| Feature ID | Source requirement | Evidence | Implementation | Test |
|---|---|---|---|---|
| M08-F01 | 04H v1.1 §11: Cash/bank accounts | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F02 | 04H v1.1 §11: Receive voucher | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F03 | 04H v1.1 §11: Payment voucher | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F04 | 04H v1.1 §11: Voucher print and ledger modal | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F05 | 04H v1.1 §11: Journal voucher | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F06 | 04H v1.1 §11: Opening account balance | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F07 | 04H v1.1 §11: Financial year | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F08 | 04H v1.1 §11: Expense category | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F09 | 04H v1.1 §11: Expense draft/post | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F10 | 04H v1.1 §11: Expense import | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F11 | 04H v1.1 §11: Cash/bank transfer | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F12 | 04H v1.1 §11: Shift open/close | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F13 | 04H v1.1 §11: Bank reconciliation | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M08-F14 | 04H v1.1 §11: Financial statements | Prior requirements + reference index where applicable | Proposed | NOT RUN |

Screenshot-level traceability is retained in the functional specification §10 and reference index. No screenshot proves backend behavior.

## 8. Verification and implementation gates

Use isolated PostgreSQL synthetic fixtures, pytest API/service tests and browser tests after M0. For every feature test valid path, missing permission, wrong tenant, invalid input, stale version and retry where applicable. Inject failure between local writes and verify rollback; run concurrent posting/allocation tests using separate connections; verify RLS under restricted runtime and frontend cache reset on tenant change. Reconcile totals and historical snapshots. No live data, production migration or external submission. Follow AGENTS.md, PLANS.md and code_review.md; FULL plan and owner approval before implementation. Independent review required.

## 9. Pending decisions

All pending decisions in the functional specification remain open. API names, logical tables, lifecycle details and release candidates are architect proposals. Final precision, recognition, credit exposure, approval thresholds, tax and fiscal policy require explicit approval where applicable. Mermaid syntax authored but not rendered or validated by a Mermaid engine. No runtime tests or code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open; the later r2 section records completed structural corrections. Runtime validation and affected policies remain pending; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-08 reference index](../references/module-08/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.

## Documentation revision r2 — D07/D09 expense and settlement — 2026-11-29

Owner-authorized correction; this section supersedes conflicting expense fields/processing above, preserving M08 IDs. Expense source stores payee reference or approved snapshot, category, effective date, description/evidence, net/tax/gross detail and versioned expense/account mapping. Recognition is distinct from settlement: paid path posts expense plus confirmed payment; unpaid path posts expense plus payable obligation without cash reduction. Subsequent full/partial payment and allocation settle that obligation through TS-04 without recognizing expense again. Unique source/posting kind prevents duplicate journals, payments and vouchers. Reversals preserve links/audit. The expense use case owns commit; TS-04 joins caller transaction; no external call inside it. Document 05 §8/§21 guard order applies and remains runtime-unverified. Tax recoverability, account mapping, recognition timing and payee rules require accountant approval.

Private screenshots 548/549/552/556/557 show vouchers, ledger drill-down, account list and expense form/status. They establish visible workflow only; expense `Pending` must not be conflated with unpaid obligation or unconfirmed provider settlement. Traceability: 04H expense requirement, MON-04–05/AUD-01/TXN-01–04 → M08 expense/payment/voucher features → Document 05 §§12,21 → AT-D07/AT-D09. Tests: paid/unpaid, later/partial payment without duplicate recognition, payee/tax attribution, source duplicate, reversal, concurrent settlement and rollback.
