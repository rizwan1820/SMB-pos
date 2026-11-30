# TS-02 — Products & Pricing

Version 1.0 | Review draft | 28 November 2026

## 1. Architecture and scope

Sources: 04B v1.1, Master v2.3 MPR-05/06/10/18–19, 04A v1.1, Module 2.zip. Reuse FastAPI, SQLAlchemy, PostgreSQL, Next.js and existing product/category CRUD. Proposed logical contracts, not verified live endpoints. Single operational branch; catalogue is business-scoped. No new stock ledger. Routes authenticate and validate; catalogue services enforce business rules; inventory and financial services own postings. UI uses shared tables, modal master creation, general/custom fields tabs and separate purchase/sale pricing panels. Tenant/user cache keys; clear cache on identity change. Every mutation checks active membership, named permission and package entitlement; cost visibility enforced in API, exports and audit views.

## 2. Logical data model

| Entity | Proposed fields and constraints |
|---|---|
| Category | business_id, id, parent_id, code, name, status, version; tenant-consistent parent, no cycles |
| Brand / Unit | business_id, id, code, name, status; unit type and dimension |
| Attribute / Value | business_id, id, name, type, value; unique within definition |
| Product | business_id, id, code, name, category_id, brand_id, description, image_ref, variant_mode, track_inventory, status, version |
| Sellable item | business_id, id, product_id, sku, base_unit_id, threshold, status, version; one item for simple product |
| Item attribute | business_id, item_id, attribute_id, value_id; unique combination per product |
| Item unit | business_id, item_id, unit_id, factor NUMERIC, version; positive factor |
| Barcode | business_id, item_id, optional unit_id, text code, active; unique active tenant code |
| Price / rule | business_id, item_id, reference/retail/wholesale NUMERIC, currency, version; separate purchase/sale tax and discount rule references |
| Tax / discount rule | business_id, code, name, method, scope, rate/value, effective version, status |
| Price batch / line | business_id, actor, operation, state, item_id, old/new value, expected version, approval, idempotency key |
| Import / row | business_id, actor, file hash, state, row index, validation result, item match, version |
| Audit / custom field | Reuse TS-01 tenant-scoped audit and typed custom field definitions/values |

UUID keys, UTC timestamps, tenant-consistent composite foreign keys and RLS with restricted runtime role. Use Decimal/NUMERIC, never float for money or quantities. Precision and rounding pending; reject values exceeding approved scale. Unique tenant SKU, active barcode, category hierarchy and variant combination enforced in database. Index tenant + search/filter keys, product foreign keys, barcode and SKU. Existing IDs retained through additive migration/backfill; detect duplicates and reconcile before constraints. No production migration until approved.

```mermaid
erDiagram
 CATEGORY ||--o{ PRODUCT : classifies
 BRAND ||--o{ PRODUCT : identifies
 PRODUCT ||--|{ SELLABLE_ITEM : contains
 SELLABLE_ITEM ||--o{ ITEM_UNIT : converts
 UNIT ||--o{ ITEM_UNIT : defines
 SELLABLE_ITEM ||--o{ BARCODE : identifies
 SELLABLE_ITEM ||--o{ ITEM_ATTRIBUTE : describes
 SELLABLE_ITEM ||--|| PRICE : prices
 PRICE_BATCH ||--o{ PRICE_BATCH_LINE : records
 SELLABLE_ITEM ||--o{ PRICE_BATCH_LINE : changes
 SELLABLE_ITEM ||--o{ STOCK_MOVEMENT : references
```

## 3. Feature workflows and proposed API contracts

All routes relative to existing API prefix. GET list supports bounded page, search, allowlisted sort and filters. POST create 201, successful update 200, pending job 202, 401 unauthenticated, 403 forbidden, 404 tenant-scoped missing, 409 conflict, 422 validation. Mutation body uses typed fields, expected version and operation key for posting/batches; never trusts client business_id, totals or cost authority. Errors return safe field/row details. All flows below are proposed.

### WF-01 — Master data

**Contract:** `/catalog/categories, /brands, /units, /attributes`.

Open list or inline add. Validate tenant, name, type and permission. Save master record; refresh selector. Failure: Reject duplicate or invalid parent; archive referenced records.

```mermaid
flowchart TD
 A["Open list or inline add"] --> B{"Validate tenant, name, type and permission?"}
 B -->|Yes| C["Save master record; refresh selector"]
 B -->|No| D["Reject duplicate or invalid parent; archive referenced records"]
```

### WF-02 — Product creation

**Contract:** `POST /catalog/products`.

Enter general and custom fields. Validate identifiers, master references and mode. Save product and sellable item(s); return ID. Failure: Show field errors; no partial catalogue write.

```mermaid
flowchart TD
 A["Enter general and custom fields"] --> B{"Validate identifiers, master references and mode?"}
 B -->|Yes| C["Save product and sellable item(s); return ID"]
 B -->|No| D["Show field errors; no partial catalogue write"]
```

### WF-03 — Variants

**Contract:** `POST /catalog/products/{id}/variants`.

Select size, colour and other attributes. Check unique combination and SKU. Create sellable variant with independent prices. Failure: Reject duplicate combination or incompatible mode.

```mermaid
flowchart TD
 A["Select size, colour and other attributes"] --> B{"Check unique combination and SKU?"}
 B -->|Yes| C["Create sellable variant with independent prices"]
 B -->|No| D["Reject duplicate combination or incompatible mode"]
```

### WF-04 — Units and conversions

**Contract:** `PUT /catalog/items/{id}/units`.

Choose base unit and alternate unit. Check positive factor and precision. Version conversion; preserve historical snapshots. Failure: Reject incompatible dimension or historical reinterpretation.

```mermaid
flowchart TD
 A["Choose base unit and alternate unit"] --> B{"Check positive factor and precision?"}
 B -->|Yes| C["Version conversion; preserve historical snapshots"]
 B -->|No| D["Reject incompatible dimension or historical reinterpretation"]
```

### WF-05 — Tax and discount setup

**Contract:** `/catalog/tax-categories, /discount-categories`.

Choose scope, method and rule. Validate fiscal policy and authorized values. Save versioned purchase/sale rule. Failure: Reject unsupported stacking or unlawful tax order.

```mermaid
flowchart TD
 A["Choose scope, method and rule"] --> B{"Validate fiscal policy and authorized values?"}
 B -->|Yes| C["Save versioned purchase/sale rule"]
 B -->|No| D["Reject unsupported stacking or unlawful tax order"]
```

### WF-06 — Product pricing

**Contract:** `PATCH /catalog/items/{id}/prices`.

Enter reference, wholesale and retail prices. Check permission, version and price rules. Save prices and audit old/new values. Failure: Reject stale version or invalid price.

```mermaid
flowchart TD
 A["Enter reference, wholesale and retail prices"] --> B{"Check permission, version and price rules?"}
 B -->|Yes| C["Save prices and audit old/new values"]
 B -->|No| D["Reject stale version or invalid price"]
```

### WF-07 — Bulk price preview

**Contract:** `POST /catalog/price-batches/preview`.

Filter brand/category/subcategory/items; select operation. Check field, amount, scope and exclusions. Return preview with versions and old/new prices. Failure: Show invalid rows; do not mutate.

```mermaid
flowchart TD
 A["Filter brand/category/subcategory/items; select operation"] --> B{"Check field, amount, scope and exclusions?"}
 B -->|Yes| C["Return preview with versions and old/new prices"]
 B -->|No| D["Show invalid rows; do not mutate"]
```

### WF-08 — Bulk price confirmation

**Contract:** `POST /catalog/price-batches/{id}/confirm`.

Confirm preview and approval if needed. Lock rows in stable order; recheck versions. Commit all selected price changes and audit batch. Failure: Rollback entire batch on conflict; request new preview.

```mermaid
flowchart TD
 A["Confirm preview and approval if needed"] --> B{"Lock rows in stable order; recheck versions?"}
 B -->|Yes| C["Commit all selected price changes and audit batch"]
 B -->|No| D["Rollback entire batch on conflict; request new preview"]
```

### WF-09 — Price reversal

**Contract:** `POST /catalog/price-batches/{id}/reverse`.

Select previous batch. Check current versions and approval. Create compensating audited price batch. Failure: Reject subsequent changes; require new reviewed preview.

```mermaid
flowchart TD
 A["Select previous batch"] --> B{"Check current versions and approval?"}
 B -->|Yes| C["Create compensating audited price batch"]
 B -->|No| D["Reject subsequent changes; require new reviewed preview"]
```

### WF-10 — Catalogue import

**Contract:** `POST /catalog/imports; POST /catalog/imports/{id}/confirm`.

Upload template and map columns. Validate all rows, identifiers and tenant references. Preview then confirm atomic bounded batch; store history. Failure: Return row errors; no ambiguous overwrite or stock posting.

```mermaid
flowchart TD
 A["Upload template and map columns"] --> B{"Validate all rows, identifiers and tenant references?"}
 B -->|Yes| C["Preview then confirm atomic bounded batch; store history"]
 B -->|No| D["Return row errors; no ambiguous overwrite or stock posting"]
```

### WF-11 — Catalogue list and export

**Contract:** `GET /catalog/products; GET /catalog/exports`.

Search, filter, sort or export. Check scope, cost visibility and bounded pagination. Return tenant results and permitted fields. Failure: Reject forbidden fields; escape spreadsheet formulas.

```mermaid
flowchart TD
 A["Search, filter, sort or export"] --> B{"Check scope, cost visibility and bounded pagination?"}
 B -->|Yes| C["Return tenant results and permitted fields"]
 B -->|No| D["Reject forbidden fields; escape spreadsheet formulas"]
```

### WF-12 — Barcode generation

**Contract:** `POST /catalog/barcode-labels`.

Select items, label size, margins and text. Check barcode uniqueness, dimensions and permissions. Render safe preview and printable labels. Failure: Reject invalid dimensions or missing barcode.

```mermaid
flowchart TD
 A["Select items, label size, margins and text"] --> B{"Check barcode uniqueness, dimensions and permissions?"}
 B -->|Yes| C["Render safe preview and printable labels"]
 B -->|No| D["Reject invalid dimensions or missing barcode"]
```

### WF-13 — Quick stock and opening stock

**Contract:** `Inventory service contract (TS-03 v1.0 available review draft; contract approval pending)`.

Choose stock in/out or opening stock. Check stock permission, quantity, cost, reason and approval. Post through inventory ledger; refresh balance. Failure: Reject insufficient stock or duplicate request; no direct quantity edit.

```mermaid
flowchart TD
 A["Choose stock in/out or opening stock"] --> B{"Check stock permission, quantity, cost, reason and approval?"}
 B -->|Yes| C["Post through inventory ledger; refresh balance"]
 B -->|No| D["Reject insufficient stock or duplicate request; no direct quantity edit"]
```

### WF-14 — Archive product

**Contract:** `POST /catalog/products/{id}/archive`.

Select archive action. Check references, permission and version. Archive; preserve historical records and valuation. Failure: Reject unsafe deletion; show remaining stock warning.

```mermaid
flowchart TD
 A["Select archive action"] --> B{"Check references, permission and version?"}
 B -->|Yes| C["Archive; preserve historical records and valuation"]
 B -->|No| D["Reject unsafe deletion; show remaining stock warning"]
```

### WF-15 — Image and custom fields

**Contract:** `POST /catalog/products/{id}/image; PATCH custom fields`.

Upload image or enter custom values. Check type, size, tenant and field definition. Store safe image reference and typed values. Failure: Reject unsafe upload or invalid custom field.

```mermaid
flowchart TD
 A["Upload image or enter custom values"] --> B{"Check type, size, tenant and field definition?"}
 B -->|Yes| C["Store safe image reference and typed values"]
 B -->|No| D["Reject unsafe upload or invalid custom field"]
```

### WF-16 — Checkout price resolution

**Contract:** `Internal pricing service`.

POS sends item, unit, price type and quantity. Validate active item, role, conversion and rules. Return server-calculated price/tax/discount snapshot. Failure: Reject unauthorized override; revalidate at posting.

```mermaid
flowchart TD
 A["POS sends item, unit, price type and quantity"] --> B{"Validate active item, role, conversion and rules?"}
 B -->|Yes| C["Return server-calculated price/tax/discount snapshot"]
 B -->|No| D["Reject unauthorized override; revalidate at posting"]
```

## 4. Transaction sequence and lifecycle

```mermaid
sequenceDiagram
 participant U as Admin
 participant F as Next.js
 participant A as FastAPI
 participant D as PostgreSQL
 U->>F: Confirm price preview
 F->>A: Batch ID, version, operation key
 A->>D: Begin; lock items; validate versions
 alt Valid
 D-->>A: Current rows
 A->>D: Write prices and audit; commit
 A-->>F: Batch result
 else Conflict
 A->>D: Rollback
 A-->>F: 409; refresh preview
 end
```

```mermaid
stateDiagram-v2
 [*] --> Draft
 Draft --> Previewed: validate
 Previewed --> Committed: confirm and commit
 Previewed --> Stale: version conflict
 Stale --> Draft: regenerate
 Previewed --> Cancelled: cancel
 Committed --> Reversed: new compensating batch
```

## 5. Integration and safeguards

Inventory owns stock in/out, opening, valuation and movement locks; product list reads derived quantity. Purchasing owns actual receipt cost; reference price is not valuation. POS resolves prices on server and stores immutable item identity, unit factor, price, tax, discount and currency snapshots. Returns use original invoice lines. FBR module validates fiscal classification and tax policy before live use. Reporting reads historical postings, not current price master. No external network inside stock/financial transaction. Import files bounded, parsed as data, no formula execution; exports escape formula injection. Image MIME/content/size checked, private tenant storage, safe rendering; barcode custom text never interpreted as HTML or PDF markup. Audit actor, time, old/new, batch, reason and approval. No direct quantity editing, no hard deletion of referenced data.

## 6. Traceability and acceptance

| Source | Workflow | Acceptance evidence required |
|---|---|---|
| 507–512 | WF-01,03,04 | Create/edit/archive masters; inline add, search/filter, size/colour and unit type; reject cross-tenant parent and duplicate variant. |
| 513–514,517 | WF-05 | Purchase/sale discount scope and tax rules; reject unlawful tax order. |
| Full-page form | WF-02–06,13,15 | All visible fields/tabs, image, flags, calculator preview, Save and Save & Edit; lock modes; opening stock through ledger. |
| 515 | WF-10,11,13,14 | List columns, filters, pagination, template, import history, stock/edit/archive; cost permission enforced. |
| 516 | WF-13,06 | Stock in/out delta and result, narration, last prices, separately authorized price changes; retry cannot duplicate movement. |
| 518 | WF-12 | Page and label dimensions, margins, custom text, company typography and product section; scan printed sample. |
| 04B/MPR-05 | WF-07–09,16 | 2% selected retail increase; excluded/wholesale unchanged; stale preview rejected; reversal cannot overwrite later change; historical bills unchanged. |
| 04B/MPR-05 | WF-04,10,12 | 10 boxes x 12 minus 5 pieces minus 2 boxes = 91; invalid import row rejected; leading zeros preserved; barcode resolves intended item. |
| TS-01 / MPR-17–19 | All | Direct API cross-tenant and entitlement tests; cache isolation; concurrent duplicate identifiers and price batches; rollback and audit verification. |

## 7. Delivery gates and pending decisions

Before implementation: approve precision, tax and discount ordering/stacking, price floors and overrides, required fields and barcode formats, unit conversions, import matching (proposed exact SKU only; create-only default), image limits, label printer and layout, and stock modal semantics. Confirm existing routes/models and migration plan against audit; reconcile with overall architecture and TS-03/04/06. M0 isolated PostgreSQL, security controls, tests and recovery must be ready. Unit tests for conversions/pricing; integration tests for tenant constraints, imports, idempotency and concurrent batches; browser tests for reference screens and scan/print. No runtime tests executed; draft does not authorize code changes. Full screenshot parity must be checked during implementation; below-fold barcode controls and hidden reference behavior remain unverified.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Corrected TS-03 availability (D02); no API/behavior change. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open. Current D06–D10 structural status is recorded in Document 05 doc-r2 and TS-03–10; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-02 reference index](../references/module-02/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.
