# TS-09 — Reporting & notifications

Version 1.0 | Draft for owner review | 28 November 2026

## 1. Authority and boundaries

Sources: 04I v1.1, Master v2.3 (MPR-15–16,17–19), TS-01–03 and [reference index](../references/module-09/README.md). Report hub follows screenshot 573 grouped cards and star favourites. Visible catalogue: Customer Outstanding Balance, Deleted Sale Invoices (use voided/reversed audit, not hard deletion), Sale Return, Customer Aging Detail/Summary, Customer Wise Profit, Product Wise Profit, User Sale Activity, Due Sale Invoices, Sales Analysis, Sale and Return Activity, Sale Invoice Detail by Product; Purchase Order Detail by Product, Purchase Analysis, Purchase Reports, Due Purchase Orders, Purchase Return, Vendor Wise Product Purchase, Goods Received Notes; Profit & Loss, Profitability, Balance Sheet, Business Summary; Vendor Ledger, Trial Balance, Chart of Accounts Sheet, Expense Report; Stock Tracking, Stock Valuation, All Stock, Low Stock. Full report parameters and lower off-screen catalogue not visible. Notifications are prior requirements, not screenshot-derived.

Retain existing FastAPI/SQLAlchemy/PostgreSQL and Next.js modular monolith; proposed logical design, not verified against live schema. Document 05 and M0 remain prerequisites. One operational branch. TS-03 owns stock movements; TS-04 owns obligation/payment/allocation/journal posting; TS-05 supplier workflow; TS-06 sales workflow; TS-07 invoice/return eligibility; TS-08 accounting UI; TS-09 read models/outbox; TS-10 fiscal adapter. No duplicate ledgers.

## 2. Logical data model

All entities carry business_id, UUID id, created_at UTC, actor_id where applicable, version for mutable drafts; tenant-consistent composite foreign keys and RLS USING/WITH CHECK; restricted nonowner runtime. Currency and money/quantity NUMERIC precision pending approved policy. No float arithmetic. Index tenant plus source, status/date/id and party/item lookup. Posted rows immutable; corrections append linked reversals. Logical names require migration mapping to existing tables.

| Entity | Additional fields | Constraints |
|---|---|---|
| REPORT_FAVOURITE | user_id, report_code | unique user/report |
| EXPORT_JOB | actor_id, report_code, filters, cutoff, state, private_object_ref, expires_at | permission recheck; private storage |
| ALERT_RULE | type, threshold, recipients, enabled, version | validated policy |
| ALERT | rule_id, source_id, state, severity, acknowledged_by | unique active dedupe key |
| NOTIFICATION_INTENT | event_id, recipient_id, channel, template_version, state | unique event/recipient/channel |
| DELIVERY_ATTEMPT | intent_id, attempt_no, provider_ref, status, safe_error | unique attempt; bounded retry |
| SCHEDULE | timezone, local_time, recipients, template, enabled | unique run per schedule/business date |

```mermaid
erDiagram
 BUSINESS ||--o{ REPORT_FAVOURITE : owns
 BUSINESS ||--o{ EXPORT_JOB : owns
 BUSINESS ||--o{ ALERT_RULE : owns
 BUSINESS ||--o{ ALERT : owns
 BUSINESS ||--o{ NOTIFICATION_INTENT : owns
 BUSINESS ||--o{ DELIVERY_ATTEMPT : owns
 BUSINESS ||--o{ SCHEDULE : owns
 ALERT_RULE ||--o{ ALERT : triggers
 NOTIFICATION_INTENT ||--o{ DELIVERY_ATTEMPT : attempts
 SCHEDULE ||--o{ NOTIFICATION_INTENT : creates
```

Cardinalities show logical ownership; optional source links and polymorphic references require typed tenant-consistent FKs or explicit link tables, not unchecked strings.

## 3. API conventions and security

All paths below are proposed, not existing routes. Prefix/version to be settled in Document 05. Verified session derives tenant; active membership, named permission and package entitlement checked server-side for every operation. Request schemas reject unknown fields, invalid scale and cross-tenant references. Never trust client totals or actor IDs. Mutating post/confirm operations require durable Idempotency-Key scoped by tenant/operation with canonical request hash and result; mismatched reuse returns 409. Draft updates use expected version. Return 401 unauthenticated, 403 unauthorized, 404 inaccessible resource, 409 conflict, 422 invalid input; no sensitive detail. Lists use bounded cursor pagination. Internal services are not public endpoints. Approval is operation-bound, single-use and invalidated by material changes.

## 4. Feature workflows and contracts

### M09-F01 — Dashboard metrics

- Contract: `GET /reports/dashboard`; permission `report.dashboard` (proposed).
- Input: local date range, as_of.
- Processing: Aggregate posted sources using approved metric definitions; separate flow and balance.
- Result: Sales, collections, credit, expenses, stock and profit metrics.
- Acceptance: 450k sales +90k prior collections not 540k sales.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Aggregate posted sources using approved metric definitions /  separate flow and balance ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Sales, collections, credit, expenses, stock and profit metrics ]
 F --> G[Return scoped data]
```

### M09-F02 — Report catalogue/favourites

- Contract: `PUT /reports/favourites/{code}`; permission `report.view` (proposed).
- Input: report code, favourite flag.
- Processing: Check report entitlement and permission; store per-user preference.
- Result: Grouped catalogue and favourites.
- Acceptance: Revoked report hidden and API denied.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Check report entitlement and permission /  store per-user preference ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Grouped catalogue and favourites ]
 F --> G[Record audit and return durable result]
```

### M09-F03 — Sales reports

- Contract: `GET /reports/sales/{code}`; permission `report.sales` (proposed).
- Input: date/customer/product/user/status, cursor.
- Processing: Use invoice/return snapshots and actor attribution.
- Result: Sales, due, aging, profit and activity drill-down.
- Acceptance: Returns and discounts reconcile.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Use invoice/return snapshots and actor attribution ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Sales, due, aging, profit and activity drill-down ]
 F --> G[Return scoped data]
```

### M09-F04 — Purchase reports

- Contract: `GET /reports/purchases/{code}`; permission `report.purchase` (proposed).
- Input: date/vendor/product/PO/GRN, cursor.
- Processing: Read purchases, receipts, credits separately.
- Result: Purchase analysis, orders, returns, vendor product, GRN.
- Acceptance: Receipt not duplicate purchase.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Read purchases, receipts, credits separately ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Purchase analysis, orders, returns, vendor product, GRN ]
 F --> G[Return scoped data]
```

### M09-F05 — Inventory reports

- Contract: `GET /reports/inventory/{code}`; permission `report.inventory` (proposed).
- Input: as_of,item/category/brand, cursor.
- Processing: Read stock movements and approved costs incl archived stock.
- Result: Tracking, valuation, all stock, low stock.
- Acceptance: Valuation ties to ledger.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Read stock movements and approved costs incl archived stock ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Tracking, valuation, all stock, low stock ]
 F --> G[Return scoped data]
```

### M09-F06 — Accounting reports

- Contract: `GET /reports/accounts/{code}`; permission `report.accounts` (proposed).
- Input: period, party, account, as_of.
- Processing: Read approved GL/subledger mappings.
- Result: Vendor ledger, trial balance, COA, expenses, financial statements.
- Acceptance: Balanced trial balance.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Read approved GL/subledger mappings ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Vendor ledger, trial balance, COA, expenses, financial statements ]
 F --> G[Return scoped data]
```

### M09-F07 — Export/drill-down

- Contract: `POST /report-exports`; permission `report.export` (proposed).
- Input: report code, filters, format.
- Processing: Recheck permission at execution/download; escape spreadsheet formulas.
- Result: Private export with expiry.
- Acceptance: Export totals equal same cutoff report.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Recheck permission at execution/download /  escape spreadsheet formulas ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Private export with expiry ]
 F --> G[Record audit and return durable result]
```

### M09-F08 — Preventive alert

- Contract: `Internal alert evaluator`; permission `alert.evaluate` (proposed).
- Input: rule, source event, tenant.
- Processing: Evaluate low stock, credit, overdue, receipt/cash discrepancy; dedupe active alert.
- Result: Alert and severity.
- Acceptance: Repeated event no duplicate alert.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Evaluate low stock, credit, overdue, receipt/cash discrepancy /  dedupe active alert ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Alert and severity ]
 F --> G[Record audit and return durable result]
```

### M09-F09 — Alert resolution

- Contract: `POST /alerts/{id}/acknowledge`; permission `alert.ack` (proposed).
- Input: reason, version.
- Processing: Check actor; acknowledge without changing source.
- Result: Audit and status.
- Acceptance: No financial mutation.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Check actor /  acknowledge without changing source ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Audit and status ]
 F --> G[Record audit and return durable result]
```

### M09-F10 — Customer notification

- Contract: `Internal notification outbox`; permission `notification.send` (proposed).
- Input: posted event, recipient, consent, template.
- Processing: Source posting commits durable outbox event atomically; after commit worker derives notification intent idempotently and revalidates recipient and entitlement.
- Result: Queued delivery.
- Acceptance: Rollback produces no notification.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Commit source outbox atomically /  worker derives intent after commit and revalidates recipient ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Queued delivery ]
 F --> G[Record audit and return durable result]
```

### M09-F11 — Daily summary schedule

- Contract: `POST /notification-schedules`; permission `notification.manage` (proposed).
- Input: local time, timezone, recipients, template, channel.
- Processing: Validate consent and report access; dedupe business date.
- Result: Schedule and run history.
- Acceptance: Timezone cutoff correct.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate consent and report access /  dedupe business date ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Schedule and run history ]
 F --> G[Record audit and return durable result]
```

### M09-F12 — Delivery retry

- Contract: `POST /notification-deliveries/{id}/retry`; permission `notification.retry` (proposed).
- Input: reason, version.
- Processing: Check prior provider outcome; bounded retry, recheck access.
- Result: Delivery status and attempts.
- Acceptance: Ambiguous delivery reconciled before retry.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Check prior provider outcome /  bounded retry, recheck access ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Delivery status and attempts ]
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
| M09-F01 | 04I v1.1 §11: Dashboard metrics | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F02 | 04I v1.1 §11: Report catalogue/favourites | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F03 | 04I v1.1 §11: Sales reports | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F04 | 04I v1.1 §11: Purchase reports | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F05 | 04I v1.1 §11: Inventory reports | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F06 | 04I v1.1 §11: Accounting reports | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F07 | 04I v1.1 §11: Export/drill-down | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F08 | 04I v1.1 §11: Preventive alert | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F09 | 04I v1.1 §11: Alert resolution | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F10 | 04I v1.1 §11: Customer notification | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F11 | 04I v1.1 §11: Daily summary schedule | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M09-F12 | 04I v1.1 §11: Delivery retry | Prior requirements + reference index where applicable | Proposed | NOT RUN |

Screenshot-level traceability is retained in the functional specification §10 and reference index. No screenshot proves backend behavior.

## 8. Verification and implementation gates

Use isolated PostgreSQL synthetic fixtures, pytest API/service tests and browser tests after M0. For every feature test valid path, missing permission, wrong tenant, invalid input, stale version and retry where applicable. Inject failure between local writes and verify rollback; run concurrent posting/allocation tests using separate connections; verify RLS under restricted runtime and frontend cache reset on tenant change. Reconcile totals and historical snapshots. No live data, production migration or external submission. Follow AGENTS.md, PLANS.md and code_review.md; FULL plan and owner approval before implementation. Independent review required.

## 9. Pending decisions

All pending decisions in the functional specification remain open. API names, logical tables, lifecycle details and release candidates are architect proposals. Final precision, recognition, credit exposure, approval thresholds, tax and fiscal policy require explicit approval where applicable. Mermaid syntax authored but not rendered or validated by a Mermaid engine. No runtime tests or code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open; the later r2 section records completed structural corrections. Runtime validation and affected policies remain pending; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-09 reference index](../references/module-09/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.

## Documentation revision r2 — D10 atomic source outbox — 2026-11-29

Owner-authorized correction; this section supersedes §4 M09-F10 and §5 wording that creates the first durable intent only after commit, preserving M09 IDs. Business posting commits a durable **source event/outbox row in the same local transaction** as its source and audit. After commit, a persistent worker claims events in short transactions with lease expiry, crash recovery and bounded concurrency; it derives notification intent idempotently using durable consumer/event/recipient/template identity. Recipient, tenant, membership, permission, consent and entitlement are rechecked at execution. Provider calls happen outside open DB transactions. Persist attempt state/safe evidence, bounded retry/backoff, failed-job inspection and authorized audited replay; monitor oldest job, lease recovery and failures. Delivery failure never reverses financial or stock posting. Internal event recovery/deduplication is distinct from external provider behavior; exactly-once delivery is not promised. Ambiguous external outcomes must be reconciled before retry where duplicates matter.

Traceability: 04I notification/reports, TXN-03/OFF-02/TEN-02/AUD-01 → M09-F08–F12 → Document 05 §§14,21 → AT-D10. Tests: crash before/after provider submission, crash after business commit, duplicate event, expired lease, recipient revocation, tenant swap, provider outage, ambiguous response, dead-letter/replay and source posting durability. TS-10 fiscal adapter uses the same source-outbox/uncertainty contract; current FBR policy remains externally unverified.
