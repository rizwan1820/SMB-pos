# TS-06 — POS & customer accounts

Version 1.0 | Draft for owner review | 28 November 2026

## 1. Authority and boundaries

Sources: 04F v1.1, Master v2.3 (MPR-09–12,17–19), TS-01–03 and [reference index](../references/module-06/README.md). Preserve full-screen two-pane POS, product tiles, stock badges, searchable customer selector, quick add, barcode focus, inclusive/exclusive tax, custom fields, draft tabs, action menu, quotation and clone options, language/fullscreen controls and payment modal. Reference negative stock badge is display evidence only. Pay Later meaning is not proven: proposed hold when goods not released, explicit credit when released. Single Print cannot silently post or imply fiscal acceptance. Quotations/orders phased; no reservation until approved.

Retain existing FastAPI/SQLAlchemy/PostgreSQL and Next.js modular monolith; proposed logical design, not verified against live schema. Document 05 and M0 remain prerequisites. One operational branch. TS-03 owns stock movements; TS-04 owns obligation/payment/allocation/journal posting; TS-05 supplier workflow; TS-06 sales workflow; TS-07 invoice/return eligibility; TS-08 accounting UI; TS-09 read models/outbox; TS-10 fiscal adapter. No duplicate ledgers.

## 2. Logical data model

All entities carry business_id, UUID id, created_at UTC, actor_id where applicable, version for mutable drafts; tenant-consistent composite foreign keys and RLS USING/WITH CHECK; restricted nonowner runtime. Currency and money/quantity NUMERIC precision pending approved policy. No float arithmetic. Index tenant plus source, status/date/id and party/item lookup. Posted rows immutable; corrections append linked reversals. Logical names require migration mapping to existing tables.

| Entity | Additional fields | Constraints |
|---|---|---|
| CUSTOMER | code, category_id, account_id, name, contacts, tax_profile, credit_limit, status | unique code; nonnegative limit |
| CART | customer_id, actor_id, code, state, version, price_mode | optimistic version; unique draft code |
| CART_LINE | cart_id, item_id, unit_id, qty, proposed_price | positive qty; server reprices |
| QUOTATION | customer_id, code, expiry, snapshot, state | unique code; no posting |
| SALE_ORDER | customer_id, quotation_id, code, state, version | unique code; no implicit stock posting |
| SALE | customer_id, cart_id, invoice_id, total, currency, effective_date | unique posted cart; immutable |
| SALE_LINE | sale_id, item_id, unit_id, qty, price, tax, discount, cost_snapshot | positive qty; immutable |

```mermaid
erDiagram
 BUSINESS ||--o{ CUSTOMER : owns
 BUSINESS ||--o{ CART : owns
 BUSINESS ||--o{ CART_LINE : owns
 BUSINESS ||--o{ QUOTATION : owns
 BUSINESS ||--o{ SALE_ORDER : owns
 BUSINESS ||--o{ SALE : owns
 BUSINESS ||--o{ SALE_LINE : owns
 CUSTOMER ||--o{ CART : selects
 CART ||--o{ CART_LINE : contains
 CUSTOMER ||--o{ QUOTATION : requests
 QUOTATION ||--o{ SALE_ORDER : may_convert
 CART ||--o{ SALE : posts
 SALE ||--o{ SALE_LINE : contains
```

Cardinalities show logical ownership; optional source links and polymorphic references require typed tenant-consistent FKs or explicit link tables, not unchecked strings.

## 3. API conventions and security

All paths below are proposed, not existing routes. Prefix/version to be settled in Document 05. Verified session derives tenant; active membership, named permission and package entitlement checked server-side for every operation. Request schemas reject unknown fields, invalid scale and cross-tenant references. Never trust client totals or actor IDs. Mutating post/confirm operations require durable Idempotency-Key scoped by tenant/operation with canonical request hash and result; mismatched reuse returns 409. Draft updates use expected version. Return 401 unauthenticated, 403 unauthorized, 404 inaccessible resource, 409 conflict, 422 invalid input; no sensitive detail. Lists use bounded cursor pagination. Internal services are not public endpoints. Approval is operation-bound, single-use and invalidated by material changes.

## 4. Feature workflows and contracts

### M06-F01 — Customer category

- Contract: `POST /customer-categories`; permission `customer.manage` (proposed).
- Input: name,status.
- Processing: Validate unique name; archive safely.
- Result: Category saved.
- Acceptance: Referenced history preserved.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate unique name /  archive safely ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Category saved ]
 F --> G[Record audit and return durable result]
```

### M06-F02 — Customer profile and quick add

- Contract: `POST /customers`; permission `customer.manage` (proposed).
- Input: name, category, account, contact, address, tax IDs, credit limit, custom fields, attachments.
- Processing: Minimal quick-add name/contact; privileged credit/account fields separately validated.
- Result: Customer available in cart.
- Acceptance: Cashier cannot self-grant credit.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Minimal quick-add name/contact /  privileged credit/account fields separately validated ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Customer available in cart ]
 F --> G[Record audit and return durable result]
```

### M06-F03 — Customer import

- Contract: `POST /customers/imports/{id}/confirm`; permission `customer.import` (proposed).
- Input: template rows, hash, mapping, versions.
- Processing: Validate and preview; explicit code match; private errors.
- Result: Import history.
- Acceptance: Ambiguous phone match not auto-merged.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate and preview /  explicit code match /  private errors ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Import history ]
 F --> G[Record audit and return durable result]
```

### M06-F04 — Product search

- Contract: `GET /pos/items`; permission `pos.sell` (proposed).
- Input: query, barcode, category, cursor.
- Processing: Resolve tenant active item and exact barcode; filter cost fields.
- Result: Product tiles and saleable stock.
- Acceptance: Leading zeros retained; negative badge not permission to oversell.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Resolve tenant active item and exact barcode /  filter cost fields ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Product tiles and saleable stock ]
 F --> G[Return scoped data]
```

### M06-F05 — Draft cart

- Contract: `PUT /pos/drafts/{id}`; permission `pos.sell` (proposed).
- Input: version, customer, lines, UOM, price mode, custom fields.
- Processing: Validate ownership and version; recalculate preview.
- Result: Saved draft; no stock or money.
- Acceptance: Multiple tabs independent; no reservation initially.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate ownership and version /  recalculate preview ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Saved draft /  no stock or money ]
 F --> G[Record audit and return durable result]
```

### M06-F06 — Quotation

- Contract: `POST /quotations`; permission `sales.quote` (proposed).
- Input: customer, expiry, reference, lines, price/tax mode, charges, notes, attachments.
- Processing: Validate preview; snapshot quotation terms; no posting.
- Result: Printable quotation; phased.
- Acceptance: Expired quote requires revalidation.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Validate preview /  snapshot quotation terms /  no posting ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Printable quotation /  phased ]
 F --> G[Record audit and return durable result]
```

### M06-F07 — Sales order / clone

- Contract: `POST /sales-orders`; permission `sales.order.create` (proposed).
- Input: quotation or clone source, customer, lines.
- Processing: Copy allowed inputs only; refresh prices and permissions; no posted IDs.
- Result: New draft/order; phased.
- Acceptance: Clone never duplicates payment or invoice.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Copy allowed inputs only /  refresh prices and permissions /  no posted IDs ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ New draft/order /  phased ]
 F --> G[Record audit and return durable result]
```

### M06-F08 — Checkout preview

- Contract: `POST /pos/preview`; permission `pos.sell` (proposed).
- Input: draft version, discounts, tax mode, charges, price type.
- Processing: Reprice server-side; check stock, permission and approval.
- Result: Totals and fingerprint.
- Acceptance: Stale price requires reconfirmation.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Reprice server-side /  check stock, permission and approval ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Totals and fingerprint ]
 F --> G[Record audit and return durable result]
```

### M06-F09 — Cash checkout

- Contract: `POST /pos/checkout`; permission `pos.checkout` (proposed).
- Input: draft, fingerprint, tendered, method, comments.
- Processing: Acquire required guards in Document 05 §8 order; recalculate server total, validate cash tender and change; post atomically. External tender follows verified-evidence policy.
- Result: Invoice, stock, journal, payment.
- Acceptance: 50 tendered 100 yields 50 change.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Acquire Document 05 ordered guards /  validate server total and cash tender /  post atomically ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Invoice, stock, journal, payment ]
 F --> G[Record audit and return durable result]
```

### M06-F10 — Credit / partial / split checkout

- Contract: `POST /pos/checkout`; permission `pos.credit` (proposed).
- Input: identified customer, payment components, terms, approval.
- Processing: Check committed exposure and confirmed payments under Document 05 §8 ordered guards; derive credit availability server-side.
- Result: Invoice, AR and payment records.
- Acceptance: Concurrent credit checks cannot exceed limit.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Check committed exposure and confirmed payments /  lock stock and party ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Invoice, AR and payment records ]
 F --> G[Record audit and return durable result]
```

### M06-F11 — Pay later / awaiting payment

- Contract: `POST /pos/drafts/{id}/hold`; permission `pos.sell` (proposed).
- Input: version, reason.
- Processing: Save draft without posting; if goods handed over use explicit authorized credit checkout.
- Result: Held draft or linked posted receivable view.
- Acceptance: No hidden walk-in credit; status distinct.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Save draft without posting /  if goods handed over use explicit authorized credit checkout ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Held draft or linked posted receivable view ]
 F --> G[Record audit and return durable result]
```

### M06-F12 — External card payment

- Contract: `POST /pos/payment-intents`; permission `pos.checkout` (proposed).
- Input: draft, amount, currency, provider reference.
- Processing: Use hosted/terminal provider; reconcile confirmed funds; no card credentials.
- Result: Pending/confirmed intent.
- Acceptance: Ambiguous response does not duplicate checkout.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Use hosted/terminal provider /  reconcile confirmed funds /  no card credentials ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Pending/confirmed intent ]
 F --> G[Record audit and return durable result]
```

### M06-F13 — Customer payment

- Contract: `POST /customer-payments`; permission `customer.collect` (proposed).
- Input: customer, amount, account, method, narration, auto flag.
- Processing: Delegate TS-04; show current and remaining balance.
- Result: Receipt and optional allocation.
- Acceptance: Later collection not new sale.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Delegate TS-04 /  show current and remaining balance ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Receipt and optional allocation ]
 F --> G[Record audit and return durable result]
```

### M06-F14 — Customer settlement

- Contract: `POST /customer-settlements`; permission `customer.allocate` (proposed).
- Input: customer, date, receivable/received rows, amounts.
- Processing: Delegate TS-04 allocation.
- Result: Settlement history.
- Acceptance: No duplicate cash.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Delegate TS-04 allocation ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Settlement history ]
 F --> G[Record audit and return durable result]
```

### M06-F15 — POS summary and statements

- Contract: `GET /pos/summary`; permission `pos.summary.view` (proposed).
- Input: date, customer, status, cursor.
- Processing: Separate draft, posted, paid/partial/due; authorized print selection.
- Result: Summary and drill-down.
- Acceptance: Due amount reconciles AR.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Separate draft, posted, paid/partial/due /  authorized print selection ]
 D --> E{Successful?}
 E -->|No| Y[Return safe error]
 E -->|Yes| F[ Summary and drill-down ]
 F --> G[Return scoped data]
```

### M06-F16 — Keyboard and print

- Contract: `POST /invoices/{id}/print-jobs`; permission `invoice.print` (proposed).
- Input: invoice id, template, copies.
- Processing: Require posted invoice; draft print visibly non-fiscal; keyboard shortcuts scoped.
- Result: Print job independent of posting.
- Acceptance: F10 payment, F2 hold, F9 pay, F8 pay/print proposed; scanner no accidental checkout.

```mermaid
flowchart TD
 A[Authorized request] --> B[Validate tenant, permission and input]
 B --> C{Valid and current?}
 C -->|No| X[Reject without effects]
 C -->|Yes| D[ Require posted invoice /  draft print visibly non-fiscal /  keyboard shortcuts scoped ]
 D --> E{Successful?}
 E -->|No| Y[Rollback local effects or reconcile external intent]
 E -->|Yes| F[ Print job independent of posting ]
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
| M06-F01 | 04F v1.1 §11: Customer category | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F02 | 04F v1.1 §11: Customer profile and quick add | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F03 | 04F v1.1 §11: Customer import | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F04 | 04F v1.1 §11: Product search | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F05 | 04F v1.1 §11: Draft cart | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F06 | 04F v1.1 §11: Quotation | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F07 | 04F v1.1 §11: Sales order / clone | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F08 | 04F v1.1 §11: Checkout preview | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F09 | 04F v1.1 §11: Cash checkout | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F10 | 04F v1.1 §11: Credit / partial / split checkout | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F11 | 04F v1.1 §11: Pay later / awaiting payment | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F12 | 04F v1.1 §11: External card payment | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F13 | 04F v1.1 §11: Customer payment | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F14 | 04F v1.1 §11: Customer settlement | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F15 | 04F v1.1 §11: POS summary and statements | Prior requirements + reference index where applicable | Proposed | NOT RUN |
| M06-F16 | 04F v1.1 §11: Keyboard and print | Prior requirements + reference index where applicable | Proposed | NOT RUN |

Screenshot-level traceability is retained in the functional specification §10 and reference index. No screenshot proves backend behavior.

## 8. Verification and implementation gates

Use isolated PostgreSQL synthetic fixtures, pytest API/service tests and browser tests after M0. For every feature test valid path, missing permission, wrong tenant, invalid input, stale version and retry where applicable. Inject failure between local writes and verify rollback; run concurrent posting/allocation tests using separate connections; verify RLS under restricted runtime and frontend cache reset on tenant change. Reconcile totals and historical snapshots. No live data, production migration or external submission. Follow AGENTS.md, PLANS.md and code_review.md; FULL plan and owner approval before implementation. Independent review required.

## 9. Pending decisions

All pending decisions in the functional specification remain open. API names, logical tables, lifecycle details and release candidates are architect proposals. Final precision, recognition, credit exposure, approval thresholds, tax and fiscal policy require explicit approval where applicable. Mermaid syntax authored but not rendered or validated by a Mermaid engine. No runtime tests or code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open; the later r2 section records completed structural corrections. Runtime validation and affected policies remain pending; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-06 reference index](../references/module-06/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.

## Documentation revision r2 — D06/D07 POS authority — 2026-11-29

Owner-authorized correction; this section supersedes conflicting input/lock wording above and preserves M06 IDs. Checkout accepts selected item, unit, quantity, authorized discount/price override request, tender details and customer/source; server re-reads price/UOM/tax/stock/credit exposure and computes final totals. Reject client `status`, calculated total, outstanding, credit availability, UOM factor, actor and tenant fields in posting commands. An override requires named permission, reason, bound/version validation and audit. Stale price or version requires recalculation and customer/operator acceptance. Cash tender is an operator record; card/bank settlement requires verified evidence and uncertain outcomes remain pending. Do not infer that a visible Pay/Pay Later/Pay & Print action confirms funds or posts credit. Separate document/payment/allocation/fiscal status.

The sales use case owns one transaction covering document, inventory, financial recognition, payment/obligation, number, audit and outbox; shared services cannot commit or make remote calls. Use Document 05 §8/§21 guard order and proposed dedicated tenant/document-type/period counter, not business-wide invoice locking. Preserve historical invoice numbers and unique tenant scope; gap/fiscal policy pending. Full rollback, durable idempotency, same-key result recovery and bounded whole-transaction 40001/40P01 retry are required; lock hierarchy remains runtime-unverified. Private screenshots 529/531/564/565/568 show customer payment/settlement, tender and awaiting-payment workflows only.

Traceability: MON-02/04/06, TXN-01–04, AUTH-01/02 → M06 checkout/customer-payment features → Document 05 §§8,10,21 → AT-D06/AT-D07. Tests: manipulated totals/status/credit/conversion, unauthorized override, stale price, unconfirmed card, concurrent checkout, checkout/adjustment, return/sale, duplicate submit, ambiguous response, number collision and atomic rollback.
