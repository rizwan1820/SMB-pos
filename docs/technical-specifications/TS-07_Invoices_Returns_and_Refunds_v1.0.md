# TS-07 — Invoices, returns & refunds

Version 1.0 | Draft for owner review | 28 November 2026

## 1. Authority and boundaries

Sources: 04G v1.1, Master v2.3 (MPR-10–12,17–19), TS-01–03 and [reference index](../references/module-07/README.md). Use separate Sales Return and POS Return navigation views over one service. Reference return type, line active checkbox, deduction, transaction type and settlement accordion are supported; deduction limits/tax effect require policy. Multi-invoice return extends single-invoice reference. Refund form supports multiple account/document rows only when linked to eligible credit and actual settlement. Posted delete icons are replaced with controlled corrections.

Retain existing FastAPI/SQLAlchemy/PostgreSQL and Next.js modular monolith; proposed logical design, not verified against live schema. Document 05 and M0 remain prerequisites. One operational branch. TS-03 owns stock movements; TS-04 owns obligation/payment/allocation/journal posting; TS-05 supplier workflow; TS-06 sales workflow; TS-07 invoice/return eligibility; TS-08 accounting UI; TS-09 read models/outbox; TS-10 fiscal adapter. No duplicate ledgers.

## 2. Logical data model

All entities carry business_id, UUID id, created_at UTC, actor_id where applicable, version for mutable drafts; tenant-consistent composite foreign keys and RLS USING/WITH CHECK; restricted nonowner runtime. Currency and money/quantity NUMERIC precision pending approved policy. No float arithmetic. Index tenant plus source, status/date/id and party/item lookup. Posted rows immutable; corrections append linked reversals. Logical names require migration mapping to existing tables.

| Entity | Additional fields | Constraints |
|---|---|---|
| INVOICE | sale_id, code, identity_snapshot, currency, totals, effective_date | unique sale/code; immutable |
| INVOICE_LINE | invoice_id, sale_line_id, item_snapshot, qty, conversion, price, discount, tax, cost | unique source line; immutable |
| RETURN | customer_id, code, channel, kind, reason, state, currency, version | unique code; immutable posted |
| RETURN_LINE | return_id, invoice_line_id nullable, item_id, qty, deduction, disposition, value_snapshot | positive qty; cumulative source cap |
| RETURN_MATCH | return_line_id, invoice_line_id, qty, approval_id | unique match leg; no duplicate stock |
| RETURN_SETTLEMENT | return_id, credit_id, payment_id nullable, allocation_id nullable | unique settlement leg; TS-04 owns money |

```mermaid
erDiagram
 BUSINESS ||--o{ INVOICE : owns
 BUSINESS ||--o{ INVOICE_LINE : owns
 BUSINESS ||--o{ RETURN : owns
 BUSINESS ||--o{ RETURN_LINE : owns
 BUSINESS ||--o{ RETURN_MATCH : owns
 BUSINESS ||--o{ RETURN_SETTLEMENT : owns
 INVOICE ||--o{ INVOICE_LINE : contains
 RETURN ||--o{ RETURN_LINE : contains
 INVOICE_LINE ||--o{ RETURN_LINE : source
 RETURN_LINE ||--o{ RETURN_MATCH : matches
 RETURN ||--o{ RETURN_SETTLEMENT : settles
```

Cardinalities show logical ownership; optional source links and polymorphic references require typed tenant-consistent FKs or explicit link tables, not unchecked strings.

## 3. API conventions and security

All paths below are proposed, not existing routes. Prefix/version to be settled in Document 05. Verified session derives tenant; active membership, named permission and package entitlement checked server-side for every operation. Request schemas reject unknown fields, invalid scale and cross-tenant references. Never trust client totals or actor IDs. Mutating post/confirm operations require durable Idempotency-Key scoped by tenant/operation with canonical request hash and result; mismatched reuse returns 409. Draft updates use expected version. Return 401 unauthenticated, 403 unauthorized, 404 inaccessible resource, 409 conflict, 422 invalid input; no sensitive detail. Lists use bounded cursor pagination. Internal services are not public endpoints. Approval is operation-bound, single-use and invalidated by material changes.

## 4. Feature workflows and contracts

### M07-F01 — Invoice search

- Contract: `GET /invoices`; permission `invoice.view` (proposed).
- Input: invoice/customer/phone/product/SKU/barcode/date/cashier/payment status/site,cursor.
- Processing: Tenant-scoped query with bounded filters.
- Result: Invoice list with due/status.
- Acceptance: Cross-tenant invoice not returned.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Tenant-scoped query with bounded filters ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Invoice list with due/status ]
 F --> G[Return scoped data]
```

### M07-F02 — Invoice print and export

- Contract: `GET /invoices/{id}/pdf`; permission `invoice.print` (proposed).
- Input: template, format.
- Processing: Render immutable identity/line/tax/currency snapshots; sanitize text.
- Result: PDF/thermal output; batch selection supported.
- Acceptance: Historical reprint unchanged.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Render immutable identity/line/tax/currency snapshots /  sanitize text ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ PDF/thermal output /  batch selection supported ]
 F --> G[Return scoped data]
```

### M07-F03 — Select source invoices

- Contract: `GET /returns/eligible-lines`; permission `return.create` (proposed).
- Input: customer, invoice ids.
- Processing: Validate same tenant/customer; return remaining eligible quantities and original snapshots.
- Result: Eligible source lines.
- Acceptance: Different prices remain distinct.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate same tenant/customer /  return remaining eligible quantities and original snapshots ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Eligible source lines ]
 F --> G[Return scoped data]
```

### M07-F04 — Linked return draft

- Contract: `POST /returns`; permission `return.create` (proposed).
- Input: source lines, qty, deduction, disposition, reason, custom fields, reference.
- Processing: Calculate original attributable discount/tax/cost; validate positive qty and deduction policy.
- Result: Draft preview.
- Acceptance: No stock or refund yet.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Calculate original attributable discount/tax/cost /  validate positive qty and deduction policy ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Draft preview ]
 F --> G[Record audit and return durable result]
```

### M07-F05 — Multi-invoice return

- Contract: `POST /returns/{id}/post`; permission `return.post` (proposed).
- Input: version, source lines, settlement plan, approval.
- Processing: Acquire party/source/item/financial guards in Document 05 §8 dependency-aware order; enforce cumulative caps; post inventory and credit once.
- Result: Consolidated internal return with original links.
- Acceptance: Ali selects bills 2,4,5; no merged price.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Acquire Document 05 ordered guards /  enforce cumulative caps /  post inventory and credit once ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Consolidated internal return with original links ]
 F --> G[Record audit and return durable result]
```

### M07-F06 — Direct stock-only return

- Contract: `POST /returns/direct`; permission `return.direct` (proposed).
- Input: items, qty, disposition, optional party/ref, evidence, reason.
- Processing: Validate permission and valuation policy; record unmatched source.
- Result: Stock document only.
- Acceptance: No automatic refund/AR/fiscal credit.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate permission and valuation policy /  record unmatched source ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Stock document only ]
 F --> G[Record audit and return durable result]
```

### M07-F07 — Match direct return later

- Contract: `POST /returns/{id}/match`; permission `return.reconcile` (proposed).
- Input: source lines, approval.
- Processing: Verify original physical movement and eligible qty; consume match once.
- Result: Linked reconciliation without second restock.
- Acceptance: Retry no duplicate movement.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Verify original physical movement and eligible qty /  consume match once ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Linked reconciliation without second restock ]
 F --> G[Record audit and return durable result]
```

### M07-F08 — Return disposition

- Contract: `POST /returns/{id}/disposition`; permission `inventory.disposition` (proposed).
- Input: line, accepted/rejected/damaged/quarantine, reason.
- Processing: Delegate TS-03; preserve physical custody and valuation rules.
- Result: Disposition movement.
- Acceptance: Damaged item not saleable.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Delegate TS-03 /  preserve physical custody and valuation rules ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Disposition movement ]
 F --> G[Record audit and return durable result]
```

### M07-F09 — Apply customer credit

- Contract: `POST /return-credits/{id}/allocate`; permission `customer.allocate` (proposed).
- Input: obligation ids, amounts.
- Processing: Lock credit and AR; delegate TS-04.
- Result: Allocation or unused advance.
- Acceptance: Unpaid return reduces AR only once.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Lock credit and AR /  delegate TS-04 ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Allocation or unused advance ]
 F --> G[Record audit and return durable result]
```

### M07-F10 — Customer refund

- Contract: `POST /customer-refunds`; permission `return.refund` (proposed).
- Input: customer, date, reference, account/document/amount rows, notes, credit id.
- Processing: Validate refundable balance and approval; external reconciliation if needed.
- Result: Refund payment and consumed credit.
- Acceptance: No duplicate refund or credit allocation.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate refundable balance and approval /  external reconciliation if needed ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Refund payment and consumed credit ]
 F --> G[Record audit and return durable result]
```

### M07-F11 — Reverse/correct return

- Contract: `POST /returns/{id}/reverse`; permission `return.reverse` (proposed).
- Input: reason, approval, version.
- Processing: Validate downstream effects and fiscal policy; linked reversal.
- Result: Immutable history.
- Acceptance: No deletion of posted return.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate downstream effects and fiscal policy /  linked reversal ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Immutable history ]
 F --> G[Record audit and return durable result]
```

### M07-F12 — Return lists and settlement detail

- Contract: `GET /returns`; permission `return.view` (proposed).
- Input: channel, date, customer, reference, status, cursor.
- Processing: Read net total, balance, reason, status, source and settlement.
- Result: Sales/POS filtered views of same return service.
- Acceptance: POS and sales do not double count.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Read net total, balance, reason, status, source and settlement ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Sales/POS filtered views of same return service ]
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
| M07-F01 | 04G v1.1 §11: Invoice search | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F02 | 04G v1.1 §11: Invoice print and export | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F03 | 04G v1.1 §11: Select source invoices | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F04 | 04G v1.1 §11: Linked return draft | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F05 | 04G v1.1 §11: Multi-invoice return | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F06 | 04G v1.1 §11: Direct stock-only return | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F07 | 04G v1.1 §11: Match direct return later | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F08 | 04G v1.1 §11: Return disposition | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F09 | 04G v1.1 §11: Apply customer credit | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F10 | 04G v1.1 §11: Customer refund | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F11 | 04G v1.1 §11: Reverse/correct return | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M07-F12 | 04G v1.1 §11: Return lists and settlement detail | Prior requirements + reference index where applicable | Proposed | NOT RUN |

Screenshot-level traceability is retained in the functional specification §10 and reference index. No screenshot proves backend behavior.

## 8. Verification and implementation gates

Use isolated PostgreSQL synthetic fixtures, pytest API/service tests and browser tests after M0. For every feature test valid path, missing permission, wrong tenant, invalid input, stale version and retry where applicable. Inject failure between local writes and verify rollback; run concurrent posting/allocation tests using separate connections; verify RLS under restricted runtime and frontend cache reset on tenant change. Reconcile totals and historical snapshots. No live data, production migration or external submission. Follow AGENTS.md, PLANS.md and code_review.md; FULL plan and owner approval before implementation. Independent review required.

## 9. Pending decisions

All pending decisions in the functional specification remain open. API names, logical tables, lifecycle details and release candidates are architect proposals. Final precision, recognition, credit exposure, approval thresholds, tax and fiscal policy require explicit approval where applicable. Mermaid syntax authored but not rendered or validated by a Mermaid engine. No runtime tests or code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open; the later r2 section records completed structural corrections. Runtime validation and affected policies remain pending; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-07 reference index](../references/module-07/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.

## Documentation revision r2 — D07 return/invoice boundary — 2026-11-29

Owner-authorized correction; this section supersedes conflicting lock/commit wording above, preserving M07 IDs. The return use case owns one transaction for source-line eligibility, disposition/stock, financial credit/refund, audit and outbox. Shared TS-03/04 services cannot commit or call external providers. Source and line locks, item/location guards, obligations/allocations and numbering follow Document 05 §8/§21 dependency-aware order with deterministic keys and implicit FK locks included. A direct stock-only return creates no automatic refund; later invoice linkage must not restock twice. Refund initiation and confirmed settlement are distinct; provider uncertainty is reconciled before retry. Preserve original invoice snapshots and linked reversals. Proposed tenant/document-type/period number counter preserves old numbers; legal gaps pending. Exact lock ranks unverified.

Traceability: INV-04/MON-05–06/TXN-01–04 → M07 invoice/return/refund features → Document 05 §§8,12,21 → AT-D07. Tests: return versus sale, concurrent cumulative return cap, FK parent contention, duplicate return/refund, concurrent numbering, deadlock retry, ambiguous provider response and complete rollback.
