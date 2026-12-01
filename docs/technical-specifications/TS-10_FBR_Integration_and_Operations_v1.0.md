# TS-10 — FBR integration & operations

Version 1.0 | Draft for owner review | 28 November 2026

## 1. Authority and boundaries

Sources: 04J v1.1, Master v2.3 (MPR-17–20), TS-01–03 and [reference index](../references/module-10/README.md). No dedicated FBR screenshot. Tax registration fields and invoice print layout are indirect references only. All fiscal workflows are proposed from existing 04J, not inferred from Balansa. Current legal regime, endpoints, credentials, payload, QR rules, timing and outage behavior require current official verification and integrator sign-off; no live calls or legal verification performed in this revision.

Retain existing FastAPI/SQLAlchemy/PostgreSQL and Next.js modular monolith; proposed logical design, not verified against live schema. Document 05 and M0 remain prerequisites. One operational branch. TS-03 owns stock movements; TS-04 owns obligation/payment/allocation/journal posting; TS-05 supplier workflow; TS-06 sales workflow; TS-07 invoice/return eligibility; TS-08 accounting UI; TS-09 read models/outbox; TS-10 fiscal adapter. No duplicate ledgers.

## 2. Logical data model

All entities carry business_id, UUID id, created_at UTC, actor_id where applicable, version for mutable drafts; tenant-consistent composite foreign keys and RLS USING/WITH CHECK; restricted nonowner runtime. Currency and money/quantity NUMERIC precision pending approved policy. No float arithmetic. Index tenant plus source, status/date/id and party/item lookup. Posted rows immutable; corrections append linked reversals. Logical names require migration mapping to existing tables.

| Entity | Additional fields | Constraints |
|---|---|---|
| FISCAL_CONFIG | regime, outlet_id, integrator, secret_ref, environment, effective_dates, state | sandbox/live separation; approved activation |
| TAX_MAPPING | item_id, HS, UOM, sale_type, tax_profile, effective_dates | versioned; no overlapping active mapping |
| FISCAL_INTENT | source_document_id, kind, config_id, payload_version, fingerprint, state, official_ref | unique required document/config environment; official ref unique within approved authority scope |
| FISCAL_ATTEMPT | intent_id, attempt_no, lease_until, response_class, safe_evidence_ref | unique attempt; no secrets |
| FISCAL_CORRECTION | original_intent_id, source_return_line_id, correction_intent_id | unique required correction leg |
| CUTOVER_APPROVAL | config_id, evidence_refs, accountant_signoff, integrator_signoff, state | explicit approval; no automatic deployment |

```mermaid
erDiagram
 BUSINESS ||--o{ FISCAL_CONFIG : owns
 BUSINESS ||--o{ TAX_MAPPING : owns
 BUSINESS ||--o{ FISCAL_INTENT : owns
 BUSINESS ||--o{ FISCAL_ATTEMPT : owns
 BUSINESS ||--o{ FISCAL_CORRECTION : owns
 BUSINESS ||--o{ CUTOVER_APPROVAL : owns
 FISCAL_CONFIG ||--o{ FISCAL_INTENT : governs
 FISCAL_INTENT ||--o{ FISCAL_ATTEMPT : attempts
 FISCAL_INTENT ||--o{ FISCAL_CORRECTION : corrected_by
 FISCAL_CONFIG ||--o{ CUTOVER_APPROVAL : approved_by
```

Cardinalities show logical ownership; optional source links and polymorphic references require typed tenant-consistent FKs or explicit link tables, not unchecked strings.

## 3. API conventions and security

All paths below are proposed, not existing routes. Prefix/version to be settled in Document 05. Verified session derives tenant; active membership, named permission and package entitlement checked server-side for every operation. Request schemas reject unknown fields, invalid scale and cross-tenant references. Never trust client totals or actor IDs. Mutating post/confirm operations require durable Idempotency-Key scoped by tenant/operation with canonical request hash and result; mismatched reuse returns 409. Draft updates use expected version. Return 401 unauthenticated, 403 unauthorized, 404 inaccessible resource, 409 conflict, 422 invalid input; no sensitive detail. Lists use bounded cursor pagination. Internal services are not public endpoints. Approval is operation-bound, single-use and invalidated by material changes.

## 4. Feature workflows and contracts

### M10-F01 — Regime onboarding

- Contract: `POST /fiscal/configurations`; permission `fiscal.configure` (proposed).
- Input: regime, registration, outlet, integrator, effective dates, approval.
- Processing: Require accountant/integrator confirmation; store secret reference only.
- Result: Disabled draft configuration.
- Acceptance: No live activation without sign-off.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Require accountant/integrator confirmation /  store secret reference only ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Disabled draft configuration ]
 F --> G[Record audit and return durable result]
```

### M10-F02 — Tax mapping

- Contract: `POST /fiscal/tax-mappings`; permission `fiscal.configure` (proposed).
- Input: item HS/UOM/sale type, tax profile, effective dates.
- Processing: Validate against approved versioned reference data.
- Result: Effective mapping.
- Acceptance: Missing mandatory mapping blocks applicable issuance.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate against approved versioned reference data ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Effective mapping ]
 F --> G[Record audit and return durable result]
```

### M10-F03 — Sandbox certification

- Contract: `POST /fiscal/sandbox-runs`; permission `fiscal.test` (proposed).
- Input: scenario, config version, synthetic payload.
- Processing: Use sandbox only; record evidence.
- Result: Scenario results.
- Acceptance: No live endpoint used.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Use sandbox only /  record evidence ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Scenario results ]
 F --> G[Record audit and return durable result]
```

### M10-F04 — Fiscal intent

- Contract: `Internal fiscal intent service`; permission `fiscal.issue` (proposed).
- Input: internal invoice/credit note, regime, payload version.
- Processing: Validate issuance policy; create durable unique intent with local posting.
- Result: Pending intent.
- Acceptance: One intent per required document.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate issuance policy /  create durable unique intent with local posting ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Pending intent ]
 F --> G[Record audit and return durable result]
```

### M10-F05 — Submit invoice

- Contract: `Internal fiscal worker`; permission `fiscal.submit` (proposed).
- Input: intent id, payload fingerprint.
- Processing: Claim lease; call approved integrator outside DB; classify response.
- Result: Accepted/rejected/uncertain.
- Acceptance: No assumed remote idempotency.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Claim committed event with lease /  call integrator outside DB /  persist classified attempt ]
 D --> E{Successful?}
 E -->|No| Y[Persist uncertain or rejected outcome /  reconcile before duplicate-risk retry]
 E -->|Yes| F[ Accepted/rejected/uncertain ]
 F --> G[Record audit and return durable result]
```

### M10-F06 — Reconcile uncertain outcome

- Contract: `POST /fiscal/intents/{id}/reconcile`; permission `fiscal.reconcile` (proposed).
- Input: verified integrator evidence, reference.
- Processing: Check official outcome before retry; lock intent.
- Result: Accepted or authorized retry/review.
- Acceptance: Timeout after acceptance no duplicate issuance.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Check official outcome before retry /  lock intent ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Accepted or authorized retry/review ]
 F --> G[Record audit and return durable result]
```

### M10-F07 — Fiscal print

- Contract: `GET /fiscal/invoices/{id}/print`; permission `invoice.print` (proposed).
- Input: internal invoice, template.
- Processing: Use actual accepted official ref/QR only; obey approved issuance policy.
- Result: Compliant print or blocked/pending state.
- Acceptance: No fabricated official number.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Use actual accepted official ref/QR only /  obey approved issuance policy ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Compliant print or blocked/pending state ]
 F --> G[Return scoped data]
```

### M10-F08 — Fiscal correction

- Contract: `POST /fiscal/corrections`; permission `fiscal.correct` (proposed).
- Input: source invoice, return lines, reason, approval.
- Processing: Map to approved note/correction regime; preserve source links.
- Result: One or more fiscal intents.
- Acceptance: Multi-invoice return may require separate notes.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Map to approved note/correction regime /  preserve source links ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ One or more fiscal intents ]
 F --> G[Record audit and return durable result]
```

### M10-F09 — Fiscal reconciliation

- Contract: `GET /fiscal/reconciliation`; permission `fiscal.report` (proposed).
- Input: date,outlet,status.
- Processing: Compare internal eligible records with accepted evidence.
- Result: Gap and duplicate report.
- Acceptance: Payment status separate.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Compare internal eligible records with accepted evidence ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Gap and duplicate report ]
 F --> G[Return scoped data]
```

### M10-F10 — Cutover and contingency

- Contract: `POST /fiscal/cutover-approvals`; permission `fiscal.admin` (proposed).
- Input: sandbox evidence, reconciliation, legal policy, sign-offs.
- Processing: Verify readiness and approved outage/rollback plan; explicit activation gate.
- Result: Approval record only; deployment separately authorized.
- Acceptance: No duplicate live submission from old/new systems.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Verify readiness and approved outage/rollback plan /  explicit activation gate ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Approval record only /  deployment separately authorized ]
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
 S->>D: Commit applicable fiscal intent, audit, result and source outbox atomically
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
| M10-F01 | 04J v1.1 §11: Regime onboarding | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M10-F02 | 04J v1.1 §11: Tax mapping | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M10-F03 | 04J v1.1 §11: Sandbox certification | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M10-F04 | 04J v1.1 §11: Fiscal intent | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M10-F05 | 04J v1.1 §11: Submit invoice | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M10-F06 | 04J v1.1 §11: Reconcile uncertain outcome | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M10-F07 | 04J v1.1 §11: Fiscal print | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M10-F08 | 04J v1.1 §11: Fiscal correction | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M10-F09 | 04J v1.1 §11: Fiscal reconciliation | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M10-F10 | 04J v1.1 §11: Cutover and contingency | Prior requirements + reference index where applicable | Proposed | NOT RUN |

Screenshot-level traceability is retained in the functional specification §10 and reference index. No screenshot proves backend behavior.

## 8. Verification and implementation gates

Use isolated PostgreSQL synthetic fixtures, pytest API/service tests and browser tests after M0. For every feature test valid path, missing permission, wrong tenant, invalid input, stale version and retry where applicable. Inject failure between local writes and verify rollback; run concurrent posting/allocation tests using separate connections; verify RLS under restricted runtime and frontend cache reset on tenant change. Reconcile totals and historical snapshots. No live data, production migration or external submission. Follow AGENTS.md, PLANS.md and code_review.md; FULL plan and owner approval before implementation. Independent review required.

## 9. Pending decisions

All pending decisions in the functional specification remain open. API names, logical tables, lifecycle details and release candidates are architect proposals. Final precision, recognition, credit exposure, approval thresholds, tax and fiscal policy require explicit approval where applicable. Mermaid syntax authored but not rendered or validated by a Mermaid engine. No runtime tests or code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open; the later r2 section records completed structural corrections. Runtime validation and affected policies remain pending; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-10 reference index](../references/module-10/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.

## Documentation revision r2 — fiscal outbox and recovery — 2026-11-29

Owner-authorized documentation closeout; stable M10 feature IDs and pending legal policies are unchanged. For an **applicable fiscal submission**, the caller's local transaction commits the unique fiscal intent, source document link, audit/result and durable source outbox event atomically. A rollback leaves no dispatchable event. The worker claims the committed event with a lease in a short transaction, calls the approved integrator outside any DB transaction, and persists attempt classification and safe evidence. An expired lease permits recovery, but a crash or timeout after external submission creates an **uncertain** outcome: reconcile verified provider/official state before any retry that could duplicate issuance. Bounded retries/backoff, durable consumer deduplication, failed-job inspection and authorized replay apply; provider exactly-once delivery is not assumed. This refines the generic sequence in §5 and aligns with [Document 05 §§14, 21.5](../architecture/Document_05_System_Architecture_v1.0.md). It does not decide whether, when or how a specific transaction must be submitted under current FBR rules.

Traceability: 04J fiscal intent/submission/reconciliation, TXN-03–04/FISC-01 → M10-F04/F05/F06/F08/F09/F10 → Document 05 AT-D10. Future isolated acceptance cases: rollback before commit yields no event; crash after local commit retains recoverable event; crash before provider submission can be safely retried; crash after provider submission remains uncertain until verified reconciliation; duplicate event/replay does not create a second local intent; expired lease is reclaimed once; ambiguous response, provider outage, delayed/out-of-order callback and rejected response preserve correct state, evidence and audit. All are **NOT RUN**. Current fiscal obligations, issuance timing, correction and outage rules require external verification and qualified review before implementation.
