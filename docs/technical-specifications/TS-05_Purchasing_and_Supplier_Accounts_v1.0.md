# TS-05 — Purchasing & supplier accounts

Version 1.0 | Draft for owner review | 28 November 2026

## 1. Authority and boundaries

Sources: 04E v1.1, Master v2.3 (MPR-07–08,12–13,17–19), TS-01–03 and [reference index](../references/module-05/README.md). Use Vendor terminology in familiar UI or tenant-configurable Supplier label. Add Goods Return Notes and Vendor Refunds explicitly. Direct-to-stock is the initial combined purchase/receipt path; separate PO/GRN and GRTN are linked workflows, not independent stock ledgers. Preserve tax/discount account selectors only for authorized mappings. Freight allocation policy pending.

Retain existing FastAPI/SQLAlchemy/PostgreSQL and Next.js modular monolith; proposed logical design, not verified against live schema. Document 05 and M0 remain prerequisites. One operational branch. TS-03 owns stock movements; TS-04 owns obligation/payment/allocation/journal posting; TS-05 supplier workflow; TS-06 sales workflow; TS-07 invoice/return eligibility; TS-08 accounting UI; TS-09 read models/outbox; TS-10 fiscal adapter. No duplicate ledgers.

## 2. Logical data model

All entities carry business_id, UUID id, created_at UTC, actor_id where applicable, version for mutable drafts; tenant-consistent composite foreign keys and RLS USING/WITH CHECK; restricted nonowner runtime. Currency and money/quantity NUMERIC precision pending approved policy. No float arithmetic. Index tenant plus source, status/date/id and party/item lookup. Posted rows immutable; corrections append linked reversals. Logical names require migration mapping to existing tables.

| Entity | Additional fields | Constraints |
|---|---|---|
| SUPPLIER | code, category_id, account_id, name, contact, tax_profile, status | unique code; archive only |
| AGREEMENT | supplier_id, type, limit, currency, effective_from/to, terms_version | nonnegative limit; approved effective range |
| PURCHASE | supplier_id, code, invoice_ref, date, due_date, type, state, total | unique supplier invoice ref subject approved exception |
| PURCHASE_LINE | purchase_id, item_id, unit_id, qty, cost, conversion, tax_snapshot | positive qty; immutable posted |
| RECEIPT_LINK | purchase_line_id, stock_receipt_line_id, expected_qty, actual_qty | unique stock receipt line; TS-03 owns movements |
| INSTALLMENT | agreement_id, schedule_version, due_date, amount | positive amount; versioned |
| SUPPLIER_RETURN | purchase_line_id, stock_return_line_id, qty, credit_id | cumulative caps; unique movement link |

```mermaid
erDiagram
 BUSINESS ||--o{ SUPPLIER : owns
 BUSINESS ||--o{ AGREEMENT : owns
 BUSINESS ||--o{ PURCHASE : owns
 BUSINESS ||--o{ PURCHASE_LINE : owns
 BUSINESS ||--o{ RECEIPT_LINK : owns
 BUSINESS ||--o{ INSTALLMENT : owns
 BUSINESS ||--o{ SUPPLIER_RETURN : owns
 SUPPLIER ||--o{ AGREEMENT : has
 SUPPLIER ||--o{ PURCHASE : receives
 PURCHASE ||--o{ PURCHASE_LINE : contains
 PURCHASE_LINE ||--o{ RECEIPT_LINK : received_by
 AGREEMENT ||--o{ INSTALLMENT : schedules
 PURCHASE_LINE ||--o{ SUPPLIER_RETURN : returned_by
```

Cardinalities show logical ownership; optional source links and polymorphic references require typed tenant-consistent FKs or explicit link tables, not unchecked strings.

## 3. API conventions and security

All paths below are proposed, not existing routes. Prefix/version to be settled in Document 05. Verified session derives tenant; active membership, named permission and package entitlement checked server-side for every operation. Request schemas reject unknown fields, invalid scale and cross-tenant references. Never trust client totals or actor IDs. Mutating post/confirm operations require durable Idempotency-Key scoped by tenant/operation with canonical request hash and result; mismatched reuse returns 409. Draft updates use expected version. Return 401 unauthenticated, 403 unauthorized, 404 inaccessible resource, 409 conflict, 422 invalid input; no sensitive detail. Lists use bounded cursor pagination. Internal services are not public endpoints. Approval is operation-bound, single-use and invalidated by material changes.

## 4. Feature workflows and contracts

### M05-F01 — Vendor category

- Contract: `POST /supplier-categories`; permission `supplier.manage` (proposed).
- Input: name,status.
- Processing: Validate tenant unique normalized name; archive referenced category safely.
- Result: Category saved.
- Acceptance: Duplicate name rejected.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate tenant unique normalized name /  archive referenced category safely ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Category saved ]
 F --> G[Record audit and return durable result]
```

### M05-F02 — Vendor profile

- Contract: `POST /suppliers`; permission `supplier.manage` (proposed).
- Input: category, account mapping, name, contacts, tax identifiers, address, coordinates, custom fields, attachments, status.
- Processing: Validate optional sensitive fields and account mapping; store private attachments.
- Result: Supplier identity and audit.
- Acceptance: Archive retains purchase history.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate optional sensitive fields and account mapping /  store private attachments ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Supplier identity and audit ]
 F --> G[Record audit and return durable result]
```

### M05-F03 — Vendor import

- Contract: `POST /suppliers/imports/{id}/confirm`; permission `supplier.import` (proposed).
- Input: batch hash, row mappings, expected versions.
- Processing: Preview template errors; match explicit supplier code; reject ambiguous updates.
- Result: Import results and history.
- Acceptance: Retry no duplicate suppliers.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Preview template errors /  match explicit supplier code /  reject ambiguous updates ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Import results and history ]
 F --> G[Record audit and return durable result]
```

### M05-F04 — Credit agreement

- Contract: `POST /suppliers/{id}/agreements`; permission `supplier.credit.manage` (proposed).
- Input: type, limit, currency, effective dates, repayment terms.
- Processing: Validate effective range and approval; version terms.
- Result: Agreement history.
- Acceptance: Limit is outstanding not cumulative turnover.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate effective range and approval /  version terms ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Agreement history ]
 F --> G[Record audit and return durable result]
```

### M05-F05 — Purchase draft

- Contract: `POST /purchases`; permission `purchase.create` (proposed).
- Input: supplier, type, date, due date, invoice ref, lines, tax/discount accounts, freight, notes, attachments.
- Processing: Validate catalogue and compute totals; snapshot on posting only.
- Result: Draft; no stock/AP.
- Acceptance: Duplicate invoice ref detected at post.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate catalogue and compute totals /  snapshot on posting only ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Draft /  no stock/AP ]
 F --> G[Record audit and return durable result]
```

### M05-F06 — Post direct purchase

- Contract: `POST /purchases/{id}/post`; permission `purchase.post` (proposed).
- Input: version, receipt, payment, approval.
- Processing: Acquire supplier/source/item/obligation guards in Document 05 §8 dependency-aware order; check exposure/upfront payment; call TS-03/04 once in caller transaction.
- Result: Receipt, obligation and confirmed payment atomically.
- Acceptance: 700k outstanding +500k purchase at 1m limit requires 200k upfront.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Acquire Document 05 ordered guards /  check exposure/upfront payment /  call TS-03/04 once ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Receipt, obligation and confirmed payment atomically ]
 F --> G[Record audit and return durable result]
```

### M05-F07 — Purchase order

- Contract: `POST /purchase-orders/{id}/approve`; permission `purchase.order.approve` (proposed).
- Input: version, lines, due date, approval.
- Processing: Validate approved commitment policy; no physical movement.
- Result: Approved PO; phased.
- Acceptance: PO alone never adds stock.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate approved commitment policy /  no physical movement ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Approved PO /  phased ]
 F --> G[Record audit and return durable result]
```

### M05-F08 — Goods received note

- Contract: `POST /receipts/{id}/post`; permission `inventory.receive` (proposed).
- Input: PO/purchase link, expected/actual, disposition, receiver, verifier, evidence.
- Processing: Validate discrepancies and cumulative receipt quantities; call stock service.
- Result: GRN and stock movements; no duplicate receipt.
- Acceptance: 100 expected/95 received/3 damaged =92 saleable.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate discrepancies and cumulative receipt quantities /  call stock service ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ GRN and stock movements /  no duplicate receipt ]
 F --> G[Record audit and return durable result]
```

### M05-F09 — Installment schedule

- Contract: `POST /suppliers/{id}/schedules`; permission `supplier.credit.manage` (proposed).
- Input: agreement and selected covered obligations, requested frequency/amount/start date; outstanding is server-derived and any supplied value is rejected on posting (see revision r2).
- Processing: Version schedule; derive forecast without assumed interest.
- Result: Due schedule and conditional payoff.
- Acceptance: 300k at 30k weekly =10 weeks absent changes.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Version schedule /  derive forecast without assumed interest ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Due schedule and conditional payoff ]
 F --> G[Record audit and return durable result]
```

### M05-F10 — Vendor payment

- Contract: `POST /supplier-payments`; permission `supplier.pay` (proposed).
- Input: supplier, amount, account, method, reference, payer, recipient, notes, auto flag.
- Processing: Delegate to TS-04; confirmed payment restores capacity.
- Result: Payment and optional allocation.
- Acceptance: Pending payment does not restore credit.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Delegate to TS-04 /  confirmed payment restores capacity ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Payment and optional allocation ]
 F --> G[Record audit and return durable result]
```

### M05-F11 — Vendor settlement

- Contract: `POST /supplier-settlements`; permission `supplier.allocate` (proposed).
- Input: supplier, payable and paid rows, allocation amounts, date, note.
- Processing: Delegate allocation; lock both sides.
- Result: Settlement record, no cash duplicate.
- Acceptance: Reject over-allocation.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Delegate allocation /  lock both sides ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Settlement record, no cash duplicate ]
 F --> G[Record audit and return durable result]
```

### M05-F12 — Goods return note

- Contract: `POST /goods-return-notes/{id}/post`; permission `supplier.return.stock` (proposed).
- Input: GRN lines, qty, disposition, reason.
- Processing: Validate cumulative physical cap and available stock; TS-03 movement.
- Result: GRTN; physical return only.
- Acceptance: No automatic AP credit.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate cumulative physical cap and available stock /  TS-03 movement ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ GRTN /  physical return only ]
 F --> G[Record audit and return durable result]
```

### M05-F13 — Purchase return credit

- Contract: `POST /purchase-returns/{id}/post`; permission `supplier.return.credit` (proposed).
- Input: invoice/receipt lines, qty, original costs/tax, GRTN link, settlement choice.
- Processing: Validate caps and approved credit; avoid duplicate physical movement.
- Result: Supplier credit and optional allocation.
- Acceptance: GRTN plus credit does not remove stock twice.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate caps and approved credit /  avoid duplicate physical movement ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Supplier credit and optional allocation ]
 F --> G[Record audit and return durable result]
```

### M05-F14 — Vendor refund

- Contract: `POST /supplier-refunds`; permission `supplier.refund.record` (proposed).
- Input: supplier, date, reference, account/document/amount rows, notes.
- Processing: Verify actual incoming funds and unused recoverable credit; TS-04.
- Result: Refund receipt and settlement.
- Acceptance: Reject duplicate credit consumption.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Verify actual incoming funds and unused recoverable credit /  TS-04 ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Refund receipt and settlement ]
 F --> G[Record audit and return durable result]
```

### M05-F15 — Supplier statement

- Contract: `GET /suppliers/{id}/statement`; permission `supplier.statement.view` (proposed).
- Input: date range, as_of, aging.
- Processing: Read consistent obligations/payments/credits/allocations; include advances.
- Result: Running balance and export.
- Acceptance: Tie to AP control account.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Read consistent obligations/payments/credits/allocations /  include advances ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Running balance and export ]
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
| M05-F01 | 04E v1.1 §11: Vendor category | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F02 | 04E v1.1 §11: Vendor profile | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F03 | 04E v1.1 §11: Vendor import | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F04 | 04E v1.1 §11: Credit agreement | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F05 | 04E v1.1 §11: Purchase draft | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F06 | 04E v1.1 §11: Post direct purchase | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F07 | 04E v1.1 §11: Purchase order | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F08 | 04E v1.1 §11: Goods received note | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F09 | 04E v1.1 §11: Installment schedule | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F10 | 04E v1.1 §11: Vendor payment | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F11 | 04E v1.1 §11: Vendor settlement | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F12 | 04E v1.1 §11: Goods return note | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F13 | 04E v1.1 §11: Purchase return credit | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F14 | 04E v1.1 §11: Vendor refund | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M05-F15 | 04E v1.1 §11: Supplier statement | Prior requirements + reference index where applicable | Proposed | NOT RUN |

Screenshot-level traceability is retained in the functional specification §10 and reference index. No screenshot proves backend behavior.

## 8. Verification and implementation gates

Use isolated PostgreSQL synthetic fixtures, pytest API/service tests and browser tests after M0. For every feature test valid path, missing permission, wrong tenant, invalid input, stale version and retry where applicable. Inject failure between local writes and verify rollback; run concurrent posting/allocation tests using separate connections; verify RLS under restricted runtime and frontend cache reset on tenant change. Reconcile totals and historical snapshots. No live data, production migration or external submission. Follow AGENTS.md, PLANS.md and code_review.md; FULL plan and owner approval before implementation. Independent review required.

## 9. Pending decisions

All pending decisions in the functional specification remain open. API names, logical tables, lifecycle details and release candidates are architect proposals. Final precision, recognition, credit exposure, approval thresholds, tax and fiscal policy require explicit approval where applicable. Mermaid syntax authored but not rendered or validated by a Mermaid engine. No runtime tests or code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open; the later r2 section records completed structural corrections. Runtime validation and affected policies remain pending; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-05 reference index](../references/module-05/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.

## Documentation revision r2 — D06–D08 supplier contracts — 2026-11-29

Owner-authorized correction; this section supersedes conflicting request/lock wording above and preserves M05 IDs. Negotiated purchase cost, tender amount and source selection are legitimate validated inputs. `outstanding`, credit availability, settlement status, totals and UOM factor are server-derived; posting schemas reject them when supplied. Vendor payment records funds/evidence through TS-04, while settlement allocates existing payment or credit to existing AP. A direct receipt, purchase invoice, voucher or settlement must not create duplicate liability or payment for the same source. The purchase use case owns begin/commit/rollback; TS-03 stock and TS-04 financial services join that transaction without commits/network I/O. Guard order follows Document 05 §8/§21, not a supplier-then-item special case; exact FK/row order awaits PostgreSQL validation.

One authoritative supplier obligation per purchase recognition source; running outstanding = posted obligations less valid allocations/credits, re-read under compatible locks. Versioned installment agreements link covered obligation IDs and due occurrences. Schedule dues are plans, never second AP. Actual confirmed payments link by allocation to obligations and separately satisfy due occurrences. Partial/missed dues leave residuals; reversals restore outstanding and satisfaction history; new purchases create obligations and enter covered scope only under approved agreement policy. Forecasts show assumptions, not posted balance. Preserve prior versions. Allocation priority, new-purchase inclusion, rescheduling, expiry, fees/penalties/interest remain pending owner/accountant policies. Familiar vendor payment/settlement fields were visually inspected in private screenshots 537/541 and the settlement form; they do not establish backend logic.

Traceability: 04E revolving/installments, MON-04–05/TXN-01–04 → M05 purchase/payment/installment features → Document 05 §§11,21 → AT-D06/AT-D07/AT-D08. Tests: tampered outstanding, unconfirmed payment, purchase/sale concurrency, simultaneous supplier payments, duplicate obligation, partial/missed/reversed dues, new purchase, schedule version, allocation cap, conditional forecast and full rollback.
