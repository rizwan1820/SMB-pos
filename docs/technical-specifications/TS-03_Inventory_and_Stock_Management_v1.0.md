# TS-03 — Inventory & Stock Management

Version 1.0 | Draft for owner review | 28 November 2026

## 1. Authority and architecture

Sources: 04C v1.1, 04A/04B v1.1, Master v2.3 MPR-06/07/11/17–19, Module 3.zip screenshots 519–522. Proposed logical design; not verified live API or migration. Document 05 and financial costing policy pending. Retain existing FastAPI, SQLAlchemy, PostgreSQL, Next.js and movement-based inventory. One operational branch per tenant. Catalogue owns sellable item/unit identifiers; inventory owns physical movements; purchasing owns supplier liability; returns owns eligibility; financial foundation owns valuation/accounting policy. No second stock ledger. Stock of Goods, Stock Audit and Stock History follow reference tables; transfer deferred. No reservation writes initially.

## 2. Data model

All records tenant-scoped UUID identifiers, UTC timestamps, composite tenant-consistent foreign keys, RLS USING/WITH CHECK and restricted runtime role. Tenant is derived from verified membership, not request body. Decimal/NUMERIC with approved precision; reject excessive scale, invalid conversion, nonpositive transaction quantity. Logical names below must be reconciled with existing tables before migration.

| Entity | Fields and constraints |
|---|---|
| Stock document | business_id, id, code, type, state, effective_at, created_at, actor_id, version, reason, source_type, source_id, approval_id; unique tenant code; posted immutable |
| Stock line | business_id, id, document_id, item_id, unit_id, quantity, conversion_factor, base_quantity, disposition, source_line_id, cost_snapshot, currency; positive quantity/factor; source links typed |
| Stock movement | business_id, id, document_line_id, item_id, location_id, disposition, signed_base_qty, transaction_qty, unit_id, conversion_snapshot, effective_at, recorded_at, actor_id, reason, reversal_of, cost_snapshot; nonzero delta, unique posting leg per source line; append-only |
| Stock balance projection | business_id, item_id, location_id, disposition, quantity, version; unique tuple; rebuildable from ledger, updated atomically; not independently editable |
| Receipt / receipt line | document_id, supplier_id, invoice_ref, receiver_id, recorder_id, verifier_id; expected, actual, accepted, damaged, missing, excess, cost, discrepancy_reason, evidence_ref; all tenant-scoped; actual = accepted + retained damaged + rejected physical quantity; missing/excess derived from expected vs actual |
| Count session | business_id, id, code, scope, state, assigned_by, audit_date, snapshot_at, version, blind_mode, policy, approved_by |
| Count line / attempt | business_id, session_id, item_id, disposition, expected_qty, snapshot_version, counted_qty nullable until counted, counter_id, counted_at, reason, attempt_no; unique session/item/disposition; attempts append-only |
| Import batch / row | business_id, id, file_hash, type, actor, state, row_no, item_id, normalized_qty, cost, validation_errors, expected_version, posted_document_id; unique batch/row |
| Reorder rule / alert | business_id, item_id, threshold, reorder_qty, state, last_event_id; dedupe active alert by item and rule |
| Operation key | business_id, operation, key, request_hash, result_id; unique tenant/operation/key, durable in posting transaction |
| Future transfer | business_id, code, source_location, destination_location, date, state, dispatch_actor, receipt_actor, lines, in_transit_qty; distinct locations, no cross-tenant transfer |

Use existing audit and approval records from TS-01. Index tenant/item/disposition/time/id, source references, document state/date, count session and import batch; bounded pagination with stable tie-breaker. Opening uniqueness per tenant/item/location/disposition via dedicated opening marker; later corrections are adjustment documents. Cost snapshots and accounting postings depend on 04D; no invented zero cost. Rejected physical goods not retained are recorded as discrepancy, not stock. Location is default branch stock location initially; no warehouse UI required.

```mermaid
erDiagram
 BUSINESS ||--o{ STOCK_DOCUMENT : owns
 STOCK_DOCUMENT ||--|{ STOCK_LINE : contains
 SELLABLE_ITEM ||--o{ STOCK_LINE : identifies
 STOCK_LINE ||--o{ STOCK_MOVEMENT : posts
 SELLABLE_ITEM ||--o{ STOCK_MOVEMENT : tracks
 SELLABLE_ITEM ||--o{ STOCK_BALANCE : projects
 STOCK_DOCUMENT ||--o| RECEIPT : details
 COUNT_SESSION ||--|{ COUNT_LINE : includes
 COUNT_LINE ||--o{ COUNT_ATTEMPT : records
 COUNT_SESSION ||--o| STOCK_DOCUMENT : adjusts
 IMPORT_BATCH ||--|{ IMPORT_ROW : validates
 IMPORT_BATCH ||--o{ STOCK_DOCUMENT : posts
 STOCK_DOCUMENT ||--o{ OPERATION_KEY : deduplicates
```

## 3. Shared posting protocol

All checkout, receipt, return, adjustment, opening, count and disposition paths call one inventory posting service inside the caller's local transaction. Acquire stable existing item/stock guard rows in sorted tenant/item/location order (including zero-balance items); re-read ledger/projection and source eligibility under lock. Check active membership, named permission, entitlement, source state/version and approval bound to exact payload. Claim durable operation key with canonical request fingerprint; same key/same payload returns prior result, different payload conflicts. Validate base quantities and eligible stock, apply append-only movement legs and projection, audit, local accounting where required and outbox atomically. No network call under transaction. Roll back all on error; retry transient conflicts with same key. Reconcile ledger against projection and accounting; never silently repair discrepancies. External notifications/export jobs run after commit. Proposed default prevents negative saleable stock; owner approval pending.

```mermaid
sequenceDiagram
 participant U as Employee UI
 participant A as FastAPI
 participant S as Inventory service
 participant D as PostgreSQL
 U->>A: Post document, version, operation key
 A->>S: Verified tenant and actor
 S->>D: Begin, claim key, acquire required parent/source then sorted item guards
 S->>D: Recheck source, approval, eligible balances
 alt Invalid or stale
 D-->>S: Conflict or validation failure
 S->>D: Rollback
 S-->>A: Safe error
 else Valid
 S->>D: Append movements, projection, audit, local journal and outbox
 S->>D: Commit
 S-->>A: Document and movement IDs
 end
 A-->>U: Result or actionable error
```

```mermaid
stateDiagram-v2
 [*] --> Draft
 Draft --> Submitted
 Submitted --> Approved
 Submitted --> Draft: revise or recount
 Approved --> Draft: material change invalidates approval
 Approved --> Posted: atomic post
 Draft --> Cancelled
 Submitted --> Cancelled
 Posted --> Reversed: linked compensating document
```

State model proposed; routine authorized posting may bypass separate approval only under approved policy. Reversal preserves original and may be partial with cumulative caps; reversed state only after full compensation.

## 4. API conventions

Relative paths below proposed. GET bounded page/page_size, allowlisted sort/filter; stable cursor or offset with tie-breaker. POST create 201, update/post 200, async export 202; 401 unauthenticated, 403 forbidden, 404 tenant-scoped missing, 409 stale/version/idempotency/stock conflict, 422 field errors. Mutations accept typed payload, expected_version and operation key where posting. Never trust client totals, actor, tenant, conversion or cost authority. Read permissions and cost redaction apply to lists, details, exports and jobs. Permission names proposed: inventory.view, inventory.cost.view, inventory.opening.post, inventory.receive, inventory.adjust, inventory.count, inventory.approve, inventory.post, inventory.reverse, inventory.export, inventory.import, inventory.disposition, inventory.transfer. Package checks cannot bypass mandatory integrity controls.

## 5. Feature workflows and acceptance tests

All workflow contracts and policies below are proposed. Each test is required evidence, not an executed result.

### WF-01 — Stock of Goods

**Trace:** INV-F01. **Contract:** `GET /inventory/stock`. **Permission:** `inventory.view`. **Input:** search, category, brand, SKU/barcode, status, page, sort.

Read tenant balances and catalogue. Authorized filters and cost visibility. Return saleable and physical quantities, UOM, code, dates, allowed prices. Failure: Reject invalid filters; show empty state.

```mermaid
flowchart TD
 A["Read tenant balances and catalogue"] --> B{"Authorized filters and cost visibility?"}
 B -->|Yes| C["Return saleable and physical quantities, UOM, code, dates, allowed prices"]
 B -->|No| D["Reject invalid filters; show empty state"]
```

**AT-01:** Search by barcode and include archived stock; redact costs. Status: not run.

### WF-02 — Filtered export

**Trace:** INV-F02. **Contract:** `POST /inventory/exports; GET /inventory/exports/{id}`. **Permission:** `inventory.export`. **Input:** format xlsx/pdf, filter snapshot, scope.

Choose format and filtered scope. Recheck export and cost permissions. Generate bounded snapshot; record export and secure download. Failure: Reject unauthorized fields; retry job safely.

```mermaid
flowchart TD
 A["Choose format and filtered scope"] --> B{"Recheck export and cost permissions?"}
 B -->|Yes| C["Generate bounded snapshot; record export and secure download"]
 B -->|No| D["Reject unauthorized fields; retry job safely"]
```

**AT-02:** Export matches filters; no formula injection or tenant leak. Status: not run.

### WF-03 — Excel import and history

**Trace:** INV-F03. **Contract:** `POST /inventory/imports; GET /inventory/imports/{id}; POST /inventory/imports/{id}/post`. **Permission:** `inventory.import + posting permission`. **Input:** file, mode opening/adjustment, effective date, version, key.

Upload template and normalize rows. Validate item matches, quantities, costs and versions. Preview then explicitly confirm; post atomic approved batch; retain row history. Failure: Return row errors; no partial posting under proposed atomic policy.

```mermaid
flowchart TD
 A["Upload template and normalize rows"] --> B{"Validate item matches, quantities, costs and versions?"}
 B -->|Yes| C["Preview then explicitly confirm; post atomic approved batch; retain row history"]
 B -->|No| D["Return row errors; no partial posting under proposed atomic policy"]
```

**AT-03:** Invalid row blocks batch; retry does not duplicate; history shows actor and results. Status: not run.

### WF-04 — Opening stock

**Trace:** INV-F08. **Contract:** `POST /inventory/openings; POST /inventory/openings/{id}/post`. **Permission:** `inventory.opening.post`. **Input:** item lines, unit, quantity, cost, date, key.

Enter physical opening count and cost. Check opening marker and approved cost. Post opening movements and opening marker atomically. Failure: Reject duplicate opening; route correction to adjustment.

```mermaid
flowchart TD
 A["Enter physical opening count and cost"] --> B{"Check opening marker and approved cost?"}
 B -->|Yes| C["Post opening movements and opening marker atomically"]
 B -->|No| D["Reject duplicate opening; route correction to adjustment"]
```

**AT-04:** Five boxes of twelve gives 60; retry stays 60. Status: not run.

### WF-05 — Receiving and discrepancy

**Trace:** INV-F08. **Contract:** `POST /inventory/receipts; POST /inventory/receipts/{id}/post`. **Permission:** `inventory.receive + inventory.post`. **Input:** supplier, invoice ref, expected/actual lines, retained damage, rejected, costs, receiver/verifier, evidence.

Count goods and compare supplier reference. Validate disposition totals, discrepancy resolution and approval. Post accepted and retained damaged quantities once; link purchasing. Failure: Keep draft or reject invalid discrepancy; no automatic liability change.

```mermaid
flowchart TD
 A["Count goods and compare supplier reference"] --> B{"Validate disposition totals, discrepancy resolution and approval?"}
 B -->|Yes| C["Post accepted and retained damaged quantities once; link purchasing"]
 B -->|No| D["Keep draft or reject invalid discrepancy; no automatic liability change"]
```

**AT-05:** 100 expected, 95 actual, 3 damaged yields 92 saleable and 3 damaged; 5 missing. Status: not run.

### WF-06 — Stock Update / adjustment

**Trace:** INV-F04. **Contract:** `POST /inventory/adjustments; POST /inventory/adjustments/{id}/post`. **Permission:** `inventory.adjust + inventory.post`. **Input:** item, direction, quantity, unit, reason, disposition, approval.

Enter stock in/out and reason. Check version, eligible balance and approval. Append signed movement and audit; refresh stock. Failure: Reject insufficient stock or stale approval.

```mermaid
flowchart TD
 A["Enter stock in/out and reason"] --> B{"Check version, eligible balance and approval?"}
 B -->|Yes| C["Append signed movement and audit; refresh stock"]
 B -->|No| D["Reject insufficient stock or stale approval"]
```

**AT-06:** Concurrent sale and adjustment cannot oversell. Status: not run.

### WF-07 — Create stock audit

**Trace:** INV-F06. **Contract:** `POST /inventory/counts; GET /inventory/counts`. **Permission:** `inventory.count`. **Input:** scope, assigned counters, audit date, blind mode.

Select all or subset of products. Validate scope and count policy. Capture expected quantities and reference versions; create session. Failure: Reject overlapping conflicting count if policy requires.

```mermaid
flowchart TD
 A["Select all or subset of products"] --> B{"Validate scope and count policy?"}
 B -->|Yes| C["Capture expected quantities and reference versions; create session"]
 B -->|No| D["Reject overlapping conflicting count if policy requires"]
```

**AT-07:** List shows code, audit by, date, status and action. Status: not run.

### WF-08 — Count entry and resume

**Trace:** INV-F06. **Contract:** `PUT /inventory/counts/{id}/lines/{line_id}; POST /inventory/counts/{id}/import`. **Permission:** `inventory.count`. **Input:** counted quantity including zero, unit, attempt, version.

Scan or search item; enter physical quantity. Validate assignment and line version. Save count attempt; resume progress; hide expected in blind mode. Failure: Reject stale edits; distinguish zero from uncounted.

```mermaid
flowchart TD
 A["Scan or search item; enter physical quantity"] --> B{"Validate assignment and line version?"}
 B -->|Yes| C["Save count attempt; resume progress; hide expected in blind mode"]
 B -->|No| D["Reject stale edits; distinguish zero from uncounted"]
```

**AT-08:** Resume partial count; zero is counted; blind API does not expose expected. Status: not run.

### WF-09 — Count review and posting

**Trace:** INV-F06. **Contract:** `POST /inventory/counts/{id}/submit; POST /inventory/counts/{id}/approve; POST /inventory/counts/{id}/post`. **Permission:** `inventory.approve + inventory.post`. **Input:** variance reason, recount, expected version, approval, key.

Review count and intervening movements. Check approved freeze/reconciliation policy and exact approval. Post approved delta once and retain count attempts. Failure: Require recount or reapproval if stale; no overwrite.

```mermaid
flowchart TD
 A["Review count and intervening movements"] --> B{"Check approved freeze/reconciliation policy and exact approval?"}
 B -->|Yes| C["Post approved delta once and retain count attempts"]
 B -->|No| D["Require recount or reapproval if stale; no overwrite"]
```

**AT-09:** 100 expected and 97 counted posts -3; intervening sale handled by approved policy. Status: not run.

### WF-10 — Stock history

**Trace:** INV-F07. **Contract:** `GET /inventory/movements; GET /inventory/movements/{id}`. **Permission:** `inventory.view`. **Input:** item, type, date range, actor, source, page, sort.

Search or filter movement history. Check tenant and source visibility. Show ID, product, SKU/barcode, brand, unit, quantity, created date, type, narration, source and actor. Failure: Redact restricted fields and source details.

```mermaid
flowchart TD
 A["Search or filter movement history"] --> B{"Check tenant and source visibility?"}
 B -->|Yes| C["Show ID, product, SKU/barcode, brand, unit, quantity, created date, type, narration, source and actor"]
 B -->|No| D["Redact restricted fields and source details"]
```

**AT-10:** POS stock out links correct order; export reconciles to ledger. Status: not run.

### WF-11 — Damage and quarantine

**Trace:** INV-F09. **Contract:** `POST /inventory/dispositions; POST /inventory/dispositions/{id}/post`. **Permission:** `inventory.disposition + inventory.post`. **Input:** item, from/to disposition, quantity, inspection, reason.

Select damaged/quarantined goods or inspection release. Check eligible source stock and approval. Post paired legs for internal transfer or outbound disposal. Failure: Reject invalid release or insufficient stock.

```mermaid
flowchart TD
 A["Select damaged/quarantined goods or inspection release"] --> B{"Check eligible source stock and approval?"}
 B -->|Yes| C["Post paired legs for internal transfer or outbound disposal"]
 B -->|No| D["Reject invalid release or insufficient stock"]
```

**AT-11:** Internal transfer preserves physical total; disposal decreases it. Status: not run.

### WF-12 — Linked customer return

**Trace:** INV-F09. **Contract:** `Internal inventory posting from 04G return service`. **Permission:** `return permission + inventory posting authorization`. **Input:** original invoice line IDs, quantities, disposition, key.

Select original lines across invoices. Lock original lines; check cumulative eligible return quantities. Post retained goods once with original cost/source snapshots. Failure: Reject duplicate or excess; financial settlement separate.

```mermaid
flowchart TD
 A["Select original lines across invoices"] --> B{"Lock original lines; check cumulative eligible return quantities?"}
 B -->|Yes| C["Post retained goods once with original cost/source snapshots"]
 B -->|No| D["Reject duplicate or excess; financial settlement separate"]
```

**AT-12:** Multi-invoice return preserves distinct original prices and caps. Status: not run.

### WF-13 — Direct stock-only return

**Trace:** INV-F09. **Contract:** `POST /inventory/direct-returns; POST /inventory/direct-returns/{id}/post`. **Permission:** `inventory.adjust + inventory.post`. **Input:** item, quantity, optional party/ref, reason, evidence, disposition.

Record unlinked returned goods. Check duplicate references and approved valuation policy. Post stock-only receipt; retain later matching marker. Failure: Hold unresolved valuation or suspected duplicate.

```mermaid
flowchart TD
 A["Record unlinked returned goods"] --> B{"Check duplicate references and approved valuation policy?"}
 B -->|Yes| C["Post stock-only receipt; retain later matching marker"]
 B -->|No| D["Hold unresolved valuation or suspected duplicate"]
```

**AT-13:** No automatic refund; later invoice match cannot restock twice. Status: not run.

### WF-14 — Supplier return

**Trace:** INV-F09. **Contract:** `Internal inventory posting from 04E supplier return service`. **Permission:** `supplier return permission + inventory posting authorization`. **Input:** receipt line, quantity, disposition, reason, key.

Select goods to return to supplier. Validate receipt reference, eligible stock and cumulative limits. Post outbound movement; notify purchasing of source reference. Failure: Reject excess or unauthorized return.

```mermaid
flowchart TD
 A["Select goods to return to supplier"] --> B{"Validate receipt reference, eligible stock and cumulative limits?"}
 B -->|Yes| C["Post outbound movement; notify purchasing of source reference"]
 B -->|No| D["Reject excess or unauthorized return"]
```

**AT-14:** Supplier credit is separate; no automatic payment. Status: not run.

### WF-15 — Low stock alerts

**Trace:** INV-F10. **Contract:** `GET /inventory/low-stock; PUT /inventory/reorder-rules/{item_id}`. **Permission:** `inventory.view / rule management`. **Input:** threshold, reorder quantity, version.

Evaluate committed saleable stock. Check threshold and active alert dedupe. Create or resolve alert; suggest replenishment. Failure: Retry outbox without duplicate alert.

```mermaid
flowchart TD
 A["Evaluate committed saleable stock"] --> B{"Check threshold and active alert dedupe?"}
 B -->|Yes| C["Create or resolve alert; suggest replenishment"]
 B -->|No| D["Retry outbox without duplicate alert"]
```

**AT-15:** Cross threshold once; recover above threshold; no automatic PO. Status: not run.

### WF-16 — Valuation and reconciliation

**Trace:** INV-F10. **Contract:** `GET /inventory/valuation; POST /inventory/reconciliation-runs`. **Permission:** `inventory.cost.view / reconciliation permission`. **Input:** as_of, filters, approved costing policy.

Read consistent ledger and cost snapshots. Check approved cost method and completeness. Report valuation and discrepancy diagnostics including archived stock. Failure: Flag incomplete cost or projection mismatch; never silently repair.

```mermaid
flowchart TD
 A["Read consistent ledger and cost snapshots"] --> B{"Check approved cost method and completeness?"}
 B -->|Yes| C["Report valuation and discrepancy diagnostics including archived stock"]
 B -->|No| D["Flag incomplete cost or projection mismatch; never silently repair"]
```

**AT-16:** Historical cost unchanged by reference price edits. Status: not run.

### WF-17 — Reversal

**Trace:** INV-F04. **Contract:** `POST /inventory/documents/{id}/reverse`. **Permission:** `inventory.reverse`. **Input:** original document, lines, quantities, reason, approval, key.

Select posted source and reversal reason. Check cumulative reversal caps and downstream dependencies. Post compensating movements and required financial reversal. Failure: Reject unsafe reversal; require corrective workflow.

```mermaid
flowchart TD
 A["Select posted source and reversal reason"] --> B{"Check cumulative reversal caps and downstream dependencies?"}
 B -->|Yes| C["Post compensating movements and required financial reversal"]
 B -->|No| D["Reject unsafe reversal; require corrective workflow"]
```

**AT-17:** Original remains immutable; repeated key does not duplicate. Status: not run.

### WF-18 — Stock Transfer — future

**Trace:** INV-F05. **Contract:** `Future /inventory/transfers and dispatch/receive actions`. **Permission:** `inventory.transfer`. **Input:** from/to branch, lines, date, status, key.

Create transfer between enabled locations. Check distinct locations, entitlement and stock. Dispatch to in-transit then receive with discrepancy reconciliation. Failure: Reject initial single-branch operation; resolve transit discrepancy.

```mermaid
flowchart TD
 A["Create transfer between enabled locations"] --> B{"Check distinct locations, entitlement and stock?"}
 B -->|Yes| C["Dispatch to in-transit then receive with discrepancy reconciliation"]
 B -->|No| D["Reject initial single-branch operation; resolve transit discrepancy"]
```

**AT-18:** Future: no double count; initial: direct API denied. Status: not run.

### WF-19 — Reserved quantity — future

**Trace:** INV-F11. **Contract:** `Future internal sales-order reservation service`. **Permission:** `future reservation permission`. **Input:** order line, item, quantity, expiry.

Request reservation for sales order. Check approved reservation policy and available stock. Reserve/release without physical movement; consume on sale. Failure: Initial release disables reservation writes.

```mermaid
flowchart TD
 A["Request reservation for sales order"] --> B{"Check approved reservation policy and available stock?"}
 B -->|Yes| C["Reserve/release without physical movement; consume on sale"]
 B -->|No| D["Initial release disables reservation writes"]
```

**AT-19:** Future: concurrent reservations cannot exceed eligible stock. Status: not run.

## 6. Traceability and release gates

| Feature | Source | Workflows | Target | Implementation / test |
|---|---|---|---|---|
| INV-F01 | 519 | WF-01/AT-01 | Initial target | Unverified / not run |
| INV-F02 | 519 | WF-02/AT-02 | Initial target | Unverified / not run |
| INV-F03 | 519 | WF-03/AT-03 | Initial target | Unverified / not run |
| INV-F04 | 519 | WF-06/AT-06, WF-17/AT-17 | Initial target | Unverified / not run |
| INV-F05 | 520 | WF-18/AT-18 | Future | Unverified / not run |
| INV-F06 | 521 | WF-07/AT-07, WF-08/AT-08, WF-09/AT-09 | Initial target | Unverified / not run |
| INV-F07 | 522 | WF-10/AT-10 | Initial target | Unverified / not run |
| INV-F08 | 04C.3 | WF-04/AT-04, WF-05/AT-05 | Initial target | Unverified / not run |
| INV-F09 | 04C.5 | WF-11/AT-11, WF-12/AT-12, WF-13/AT-13, WF-14/AT-14 | Initial target | Unverified / not run |
| INV-F10 | 04C.6 | WF-15/AT-15, WF-16/AT-16 | Initial target | Unverified / not run |
| INV-F11 | 519 | WF-19/AT-19 | Future | Unverified / not run |

## 7. Security, migration and regression gates

- Apply TEN-01–07, AUTH-01–03, INV-01–05, TXN-01–04, MON-01–06, AUD-01–03, DB-01 and TST-01–03 from repository workflow. Named permissions at every protected operation; deny cross-tenant joins, guessed IDs, direct API access, stale membership, cost leaks and export/job access after revocation. Clear tenant/user caches on identity changes. Restrict uploads by size/type, validate spreadsheet cells as data, neutralize formula injection, sanitize PDF text, use scoped evidence storage and expiring authorized download links.
- Additive Alembic migrations only after approved FULL plan. Audit existing movement sources, duplicate openings, orphan references, quantity precision, negative balances and receipt paths. Backfill stable item/location mappings; reconcile before enforcing constraints. Never manufacture historical costs or actors. Preserve IDs/history; isolate unresolved records. Backup and restore rehearsal, upgrade test on disposable PostgreSQL, no production migration without explicit approval.
- Test parallel checkout vs adjustment, count vs sale, duplicate receipt, two concurrent opening imports, return caps, deadlock retry, failed local journal/outbox rollback, RLS under restricted role, tenant cache switch, revoked user, stale approval, export redaction, archived inventory, precision and conversion snapshots. Reconcile ledger, projection, valuation and financial journal; no silent repairs. Record exact commands and results; no tests executed here.
- UI: compact sortable tables, filters, search, empty/loading/error states, bounded page size (reference 25), keyboard/barcode entry, import preview and history, status labels, accessible controls. Stock Update uses same service as product quick actions. Transfer hidden/disabled until enabled; reserved quantity hidden or explicitly not enabled. Effective date separate from creation timestamp; timezone and currency from tenant settings.

## 8. Pending decisions and dependencies

Owner must approve negative stock policy, freeze versus reconciliation during counts (including count-time movement ordering), independent verifier and approval thresholds, cost method and rounding, damage write-down, backdating and closed periods, import matching and atomic batch size, evidence retention, export scope, reservation and transfer release timing. Proposed initial defaults: no negative saleable stock, atomic import, draft/approve/post for sensitive discrepancies, optional blind count. No implementation of unresolved posting policies. Dependencies: TS-01 membership/approval, TS-02 item/unit/barcode, 04D accounting and costing, 04E receipt/liability, 04G returns, 04I alerts, Document 05 architecture and M0 test infrastructure. Screenshot forms were not supplied; hidden workflows are our proposed design, not claims about Balansa. No code, master or repository changes. All contracts require owner approval and independent review before implementation.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open; the later r2 section records completed structural corrections. Runtime validation and affected policies remain pending; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-03 reference index](../references/module-03/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.

## Documentation revision r2 — D07 shared posting contract — 2026-11-29

Owner-authorized structural correction; this section supersedes conflicting lock/commit wording above without changing WF IDs. [Document 05 §8 and §21](../architecture/Document_05_System_Architecture_v1.0.md) define the proposed cross-module order. A caller-owned purchase, sale, return or adjustment transaction claims durable idempotency, obtains required parent/source guards then deterministic item/location guards (and later financial/numbering guards), re-reads stock and writes movement/projection/cost/audit/outbox atomically. TS-03 never independently commits or calls a network provider. A stock-only return and later invoice match cannot add stock twice; source movement identity is unique. Implicit product/location/receipt FK locks and missing guard-row creation must be included in the implementation lock map. The exact hierarchy is **runtime unverified** until isolated PostgreSQL tests pass.

Traceability: INV-01–05/TXN-01–04 → WF-05/06/07/09/12/13/14/17 → Document 05 §21.2 → AT-D07. Tests: checkout versus adjustment, purchase versus sale, return versus sale, zero stock race, opposite item orders, duplicate source/retry, rollback after stock write, FK parent contention and 40001/40P01 complete retry. Costing, negative stock, count and UOM policies remain pending.
