# TS-04 — Financial transaction foundation

Version 1.0 | Draft for owner review | 28 November 2026

## 1. Authority and boundaries

Sources: 04D v1.1, Master v2.3 (MPR-02,08–15,17–19), TS-01–03 and [reference index](../references/module-04/README.md). Use settlement tables and ledger drill-down as shared UI components. Financial foundation is an internal service, not a second Accounts menu. The reference account selectors must resolve to approved tenant account mappings; auto settlement is an allocation, not a payment. No policy can be inferred from screenshots.

Retain existing FastAPI/SQLAlchemy/PostgreSQL and Next.js modular monolith; proposed logical design, not verified against live schema. Document 05 and M0 remain prerequisites. One operational branch. TS-03 owns stock movements; TS-04 owns obligation/payment/allocation/journal posting; TS-05 supplier workflow; TS-06 sales workflow; TS-07 invoice/return eligibility; TS-08 accounting UI; TS-09 read models/outbox; TS-10 fiscal adapter. No duplicate ledgers.

## 2. Logical data model

All entities carry business_id, UUID id, created_at UTC, actor_id where applicable, version for mutable drafts; tenant-consistent composite foreign keys and RLS USING/WITH CHECK; restricted nonowner runtime. Currency and money/quantity NUMERIC precision pending approved policy. No float arithmetic. Index tenant plus source, status/date/id and party/item lookup. Posted rows immutable; corrections append linked reversals. Logical names require migration mapping to existing tables.

| Entity | Additional fields | Constraints |
|---|---|---|
| OBLIGATION | party_id, source_id, direction, amount, currency, due_date, state | unique source/direction; amount positive |
| PAYMENT | party_id, account_id, amount, method, status, reference, effective_at | positive amount; unique confirmed provider event |
| ALLOCATION | payment_or_credit_id, obligation_id, amount, reversal_of | positive amount; same party/currency; cumulative caps under lock |
| CREDIT | source_id, party_id, amount, kind, state | unique source leg; unused balance derived |
| JOURNAL | source_id, code, effective_date, currency, reversal_of, state | unique source posting kind; balanced at commit |
| JOURNAL_LINE | journal_id, account_id, debit, credit, narration | exactly one positive side |
| COST_EVENT | item_id, stock_line_id, qty, value, policy_version | unique stock posting leg; immutable |

```mermaid
erDiagram
 BUSINESS ||--o{ OBLIGATION : owns
 BUSINESS ||--o{ PAYMENT : owns
 BUSINESS ||--o{ ALLOCATION : owns
 BUSINESS ||--o{ CREDIT : owns
 BUSINESS ||--o{ JOURNAL : owns
 BUSINESS ||--o{ JOURNAL_LINE : owns
 BUSINESS ||--o{ COST_EVENT : owns
 OBLIGATION ||--o{ ALLOCATION : settled_by
 PAYMENT ||--o{ ALLOCATION : funds
 CREDIT ||--o{ ALLOCATION : funds
 JOURNAL ||--o{ JOURNAL_LINE : contains
```

Cardinalities show logical ownership; optional source links and polymorphic references require typed tenant-consistent FKs or explicit link tables, not unchecked strings.

## 3. API conventions and security

All paths below are proposed, not existing routes. Prefix/version to be settled in Document 05. Verified session derives tenant; active membership, named permission and package entitlement checked server-side for every operation. Request schemas reject unknown fields, invalid scale and cross-tenant references. Never trust client totals or actor IDs. Mutating post/confirm operations require durable Idempotency-Key scoped by tenant/operation with canonical request hash and result; mismatched reuse returns 409. Draft updates use expected version. Return 401 unauthenticated, 403 unauthorized, 404 inaccessible resource, 409 conflict, 422 invalid input; no sensitive detail. Lists use bounded cursor pagination. Internal services are not public endpoints. Approval is operation-bound, single-use and invalidated by material changes.

## 4. Feature workflows and contracts

### M04-F01 — Calculate totals

- Contract: `POST /financial/preview`; permission `financial.preview` (proposed).
- Input: authorized source/selected product and unit, quantity, requested discount/charges and optional permission-gated manual price; prices, conversion factor, tax and totals are server-derived for posting (see revision r2).
- Processing: Validate scale and policy; compute line and bill totals server-side; allocate residual deterministically.
- Result: No posting; return calculation fingerprint and totals.
- Acceptance: Inclusive/exclusive and rounding fixtures; stale policy rejected.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate scale and policy /  compute line and bill totals server-side /  allocate residual deterministically ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ No posting /  return calculation fingerprint and totals ]
 F --> G[Record audit and return durable result]
```

### M04-F02 — Post obligation

- Contract: `POST /financial/obligations`; permission `financial.post` (proposed).
- Input: source document, party, direction, due date, currency, lines.
- Processing: Lock party exposure; validate source uniqueness and account mappings; generate balanced posting.
- Result: Obligation and journal committed with source.
- Acceptance: 50,000 invoice with 20,000 payment leaves 30,000; retry no duplicate.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Lock party exposure /  validate source uniqueness and account mappings /  generate balanced posting ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Obligation and journal committed with source ]
 F --> G[Record audit and return durable result]
```

### M04-F03 — Record payment

- Contract: `POST /payments`; permission `payment.record` (proposed).
- Input: party, authorized account, method, tender amount, effective date and reference; settlement status is server-owned and external confirmation requires verified evidence (see revision r2).
- Processing: Validate account and confirmed funds; lock party; create payment and journal once.
- Result: Confirmed payment or pending external intent.
- Acceptance: Later 10,000 collection reduces AR not revenue.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate account and confirmed funds /  lock party /  create payment and journal once ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Confirmed payment or pending external intent ]
 F --> G[Record audit and return durable result]
```

### M04-F04 — Allocate settlement

- Contract: `POST /settlements`; permission `payment.allocate` (proposed).
- Input: party, payment/credit ids, obligation ids, amounts, auto flag.
- Processing: Lock both sides in the global order; cap both remaining balances. Allocation priority awaits owner policy.
- Result: Allocation records; no second cash movement.
- Acceptance: One payment across two invoices; reject cross-party and over-allocation.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Lock both sides in global order /  apply approved allocation policy /  cap both remaining balances ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Allocation records /  no second cash movement ]
 F --> G[Record audit and return durable result]
```

### M04-F05 — Apply credit or advance

- Contract: `POST /financial/credits/apply`; permission `financial.credit.apply` (proposed).
- Input: credit source, target obligation, amount.
- Processing: Validate unused credit and currency; lock credit and obligation; apply once.
- Result: Reduced exposure without new cash.
- Acceptance: Refund and allocation cannot consume same credit.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate unused credit and currency /  lock credit and obligation /  apply once ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Reduced exposure without new cash ]
 F --> G[Record audit and return durable result]
```

### M04-F06 — Post opening balance

- Contract: `POST /financial/openings`; permission `financial.opening` (proposed).
- Input: party/account, amount, date, source, approval.
- Processing: Validate migration batch and control mapping; reconcile opening entry.
- Result: Dated journal and subledger opening.
- Acceptance: Reject repeated opening marker.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate migration batch and control mapping /  reconcile opening entry ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Dated journal and subledger opening ]
 F --> G[Record audit and return durable result]
```

### M04-F07 — Calculate inventory cost

- Contract: `Internal costing service`; permission `inventory.cost` (proposed).
- Input: item, receipt quantity/cost, existing value, policy.
- Processing: Lock item; use approved costing policy; snapshot cost at sale.
- Result: Cost event and journal with stock source.
- Acceptance: 100 at 100 plus 50 at 130 = 110 average if approved.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Lock item /  use approved costing policy /  snapshot cost at sale ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Cost event and journal with stock source ]
 F --> G[Record audit and return durable result]
```

### M04-F08 — Reverse posting

- Contract: `POST /financial/postings/{id}/reverse`; permission `financial.reverse` (proposed).
- Input: original id, reason, approval, version.
- Processing: Validate open period and dependent allocations; create linked inverse entries.
- Result: Immutable original and reversal.
- Acceptance: Replay rejected; closed period cannot edit.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate open period and dependent allocations /  create linked inverse entries ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Immutable original and reversal ]
 F --> G[Record audit and return durable result]
```

### M04-F09 — Reconcile balances

- Contract: `GET /financial/reconciliation`; permission `financial.reconcile` (proposed).
- Input: as_of, account, party.
- Processing: Compare subledger and GL at consistent cutoff; flag differences.
- Result: Read-only discrepancies.
- Acceptance: AR/AP and inventory tie to control accounts.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Compare subledger and GL at consistent cutoff /  flag differences ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Read-only discrepancies ]
 F --> G[Return scoped data]
```

### M04-F10 — Recover external payment

- Contract: `POST /payments/{id}/reconcile`; permission `payment.reconcile` (proposed).
- Input: provider reference, verified evidence.
- Processing: Check provider outside DB; lock intent; deduplicate confirmed event.
- Result: Confirmed/failed/uncertain status.
- Acceptance: Timeout after remote acceptance does not double post.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Check provider outside DB /  lock intent /  deduplicate confirmed event ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Confirmed/failed/uncertain status ]
 F --> G[Record audit and return durable result]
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
| M04-F01 | 04D v1.1 §11: Calculate totals | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M04-F02 | 04D v1.1 §11: Post obligation | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M04-F03 | 04D v1.1 §11: Record payment | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M04-F04 | 04D v1.1 §11: Allocate settlement | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M04-F05 | 04D v1.1 §11: Apply credit or advance | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M04-F06 | 04D v1.1 §11: Post opening balance | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M04-F07 | 04D v1.1 §11: Calculate inventory cost | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M04-F08 | 04D v1.1 §11: Reverse posting | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M04-F09 | 04D v1.1 §11: Reconcile balances | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M04-F10 | 04D v1.1 §11: Recover external payment | Prior requirements + reference index where applicable | Proposed | NOT RUN |

Screenshot-level traceability is retained in the functional specification §10 and reference index. No screenshot proves backend behavior.

## 8. Verification and implementation gates

Use isolated PostgreSQL synthetic fixtures, pytest API/service tests and browser tests after M0. For every feature test valid path, missing permission, wrong tenant, invalid input, stale version and retry where applicable. Inject failure between local writes and verify rollback; run concurrent posting/allocation tests using separate connections; verify RLS under restricted runtime and frontend cache reset on tenant change. Reconcile totals and historical snapshots. No live data, production migration or external submission. Follow AGENTS.md, PLANS.md and code_review.md; FULL plan and owner approval before implementation. Independent review required.

## 9. Pending decisions

All pending decisions in the functional specification remain open. API names, logical tables, lifecycle details and release candidates are architect proposals. Final precision, recognition, credit exposure, approval thresholds, tax and fiscal policy require explicit approval where applicable. Mermaid syntax authored but not rendered or validated by a Mermaid engine. No runtime tests or code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open; the later r2 section records completed structural corrections. Runtime validation and affected policies remain pending; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-04 reference index](../references/module-04/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.

## Documentation revision r2 — D06/D07 financial authority — 2026-11-29

Owner-authorized correction; this section supersedes conflicting input and lock wording above, preserving M04 feature IDs. Inputs to preview may include requested price/unit/quantity only as advisory, or an explicit authorized override; final posting derives catalog price, UOM factor, tax, totals, party outstanding/credit availability and settlement status server-side. Strict posting schemas reject supplied `status`, `outstanding`, `credit_available`, computed totals/conversion and actor/tenant fields. Authorized manual price requires permission, bounds/version check, reason and audit; stale price triggers recalculation and acceptance. Cash received is operator-recorded; external confirmation requires verified provider event/query or approved manual-bank evidence, with amount/currency/merchant match and dedupe. No unconfirmed payment is marked settled. Keep document, payment, allocation and fiscal status separate. Current fields in §4 M04-F payment input are superseded accordingly.

One AP/AR obligation, payment, allocation and journal source per unique posting kind. Payment entry and settlement are distinct; an allocation does not create a second payment. Outstanding derives from posted obligations minus valid allocations/credits, locked and capped atomically. Voucher views reuse posting IDs. Caller owns transaction/commit; TS-04 services neither commit nor make provider calls. Use Document 05 §8/§21 dependency-aware guard order, durable tenant/operation/key plus fingerprint/result, source uniqueness, full rollback and bounded complete retry for 40001/40P01. Recover committed result after ambiguous response. Numbering uses proposed dedicated tenant/document-type/period counter, with legal gap policy pending. Lock ranks and counter behavior remain PostgreSQL-unverified.

Traceability: MON-01–06/PAY-01–03/TXN-01–04 → M04 financial preview/payment/allocation/journal contracts → Document 05 §§8,10,21 → AT-D06/AT-D07. Tests reject manipulated status/total/outstanding/conversion, unauthorized or stale override, unconfirmed provider result, excess allocation, simultaneous party payments, duplicate source/key, FK parent contention, counter collision, deadlock retry and rollback. Allocation priority, account mapping, numbering-gap and payment evidence policies remain gated.
