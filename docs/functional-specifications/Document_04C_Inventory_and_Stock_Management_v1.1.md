# Inventory & stock management

DOCUMENT 04C / VERSION 1.1 / Draft for owner review

## 04C.1 — Scope and baseline

References: Master Product Requirements v2.3, MPR-06, 07, 11, 17–19; Documents 04A v1.1 and 04B v1.1. Retain existing movement-based inventory, opening, receiving, sale, return, adjustment and low-stock capabilities. Improve locking, traceability, costing and reconciliation. Existing functionality is source-audited, not runtime-certified.

Proposed navigation: Stock of Goods, Stock Receiving, Stock Audit, Stock History, Damaged Stock, Low Stock, Stock Valuation. Opening Stock, Stock Update and import/history are actions on Stock of Goods. Stock Transfer and reservations remain future scope under the confirmed single operational branch model. All users share business inventory.

## 04C.2 — Stock overview and ledger

Search and filter by product, variant, SKU, barcode, brand, category, status and location where enabled. Show base unit, saleable quantity, damaged/quarantined quantity, minimum threshold, last movement and authorized valuation. Include archived items with remaining stock.

Every posted movement records tenant, product/variant, signed base quantity, transaction unit and conversion snapshot, disposition/location, source document and line, actor, effective date, recorded time and reason. Stock is derived from movements; no direct quantity edits. Corrections use linked compensating movements, not deletion. All posting paths share locking, atomicity and durable duplicate prevention. Reject sales or outbound adjustments exceeding eligible stock under the approved policy.

## 04C.3 — Opening stock and receiving

Opening stock: authorized user selects products, enters counted quantities, unit, effective date and approved opening cost; preview, validate and post with audit history. Import supports row validation and explicit confirmation. Prevent duplicate opening balances; later corrections use adjustments.

Receiving: select supplier and invoice or receipt reference; enter expected items, quantities and actual receipt costs; physically count received items and record accepted, damaged, missing or excess quantities. Capture receiver, recorder and verifier (if required), date, discrepancy reason and optional evidence. Drafts do not affect stock. Resolve discrepancies or obtain approval before posting accepted quantities.

Example: invoice says 100 pieces; 95 arrive, of which 3 are damaged. Post 92 saleable and 3 quarantined/damaged if retained; record 5 missing. Supplier liability and claims follow purchasing rules in 04E; do not silently reduce the supplier invoice. One receipt posts stock once even if a purchase invoice is linked later.

## 04C.4 — Physical counts and adjustments

Create a count session for all products or selected categories, locations or SKUs. Assign counters; capture expected quantity and count reference time. Support barcode search, manual entry, zero counts, saved progress and import of validated count sheets. Proposed blind-count mode hides expected quantities from counters.

Compare counted and expected stock, display variance and value to authorized users, require reasons and recount/approval according to policy. Account for movements during counting using an approved freeze or reconciliation method; reject stale comparisons. Posting creates only the approved difference, once. Example: expected 100, counted 97, no intervening movements: adjustment −3.

Manual adjustments require direction, quantity, unit, reason and permission; sensitive changes require approval. Preserve the original count, recount, variance, requester, approver and resulting movement. No stock adjustment automatically creates a customer refund or supplier payment.

## 04C.5 — Disposition and returns

Separate saleable, damaged and quarantined stock. Quarantine release requires inspection and permission. Damage, loss, disposal and supplier return have distinct reasons and movements. Internal disposition transfers preserve total physical stock; disposal reduces it.

Linked single- and multi-invoice customer returns preserve original line references and cumulative quantity caps. Direct stock returns use optional references and explicit disposition; prevent duplicate restocking if a source invoice is identified later. Financial settlement is separate and follows 04G/04H. Supplier returns reference the original receipt where possible; financial credits follow 04E.

## 04C.6 — Replenishment and valuation

Configure minimum stock and optional reorder quantity per item; evaluate saleable stock after committed movements. Show low/out-of-stock lists, configurable alerts, recipients and deduplication. Suggested replenishment is not an automatic purchase order.

Valuation uses approved receipt/opening costs and costing policy, not current retail or reference purchase price. Preserve historical cost snapshots; include archived stock and report damaged stock separately. Cost visibility requires permission. Moving weighted average versus FIFO, write-downs and financial posting rules remain pending in 04D.

## 04C.7 — Advanced capabilities and controls

Multiple warehouses, branch transfers, bins, reservations, batch/serial/expiry tracking and demand forecasting are proposed later capabilities. If enabled, transfers require source/destination, dispatch/receipt accountability and in-transit reconciliation; do not double-count stock. No hardcoded business names, units or categories.

Apply tenant isolation, subscription entitlements and backend permissions to every query and operation. Preserve historical access according to approved subscription policy. Record approval, reversal and export events; paginate large lists and protect cost fields. Use business timezone for reporting and configured currency for valuation.

## 04C.8 — Acceptance criteria

Receive five boxes of twelve pieces; sell seven pieces; verify 53 pieces remain. Retry the receipt and verify no duplicate movement. Reject invalid conversions, unauthorized or cross-tenant references and stale approvals.

Count 97 against 100; post −3 once after approval. Test intervening sales, concurrent checkout/adjustment and rollback on posting failure. Verify no unexplained negative saleable stock.

Receive 95 of 100 expected, including three damaged; verify 92 saleable, three damaged/quarantined and five missing. Confirm receipt and invoice linkage does not post twice.

Return items across multiple invoices and verify original references, cumulative caps and disposition; direct stock-only return creates no automatic refund. Reconcile ledger totals to stock overview, valuation and historical reports; include archived items.

Verify low-stock alerts after posting, no duplicate alert on retry, restricted cost visibility, package limits and tenant isolation. Test opening import validation, count resumption and audit export. Evidence requires isolated PostgreSQL and regression tests.

## 04C.9 — Decisions for owner review

Proposed defaults: no negative saleable stock; draft/approve/post for counts and discrepancies; optional independent verifier; blind count option; saleable-only replenishment threshold. Confirm count freeze versus movement reconciliation, approval thresholds, quantity precision, costing method, damage write-down policy and warehouse release scope.

Dependencies: 04A permissions/entitlements, 04B catalogue/units, 04D financial foundation, 04E purchasing, 04G returns, 04I notifications. This document is a functional draft, not implementation authorization. No changes to the master document or existing application are made.

## 04C.10 — Reference reconciliation (28 November 2026)

Source: Module 3.zip, four screenshots; only visible list screens are evidence, not hidden forms or posting behavior. Reference paths relative to docs/references/module-03/.

| Feature ID | Screenshot | Visible feature / target behavior | Release |
|---|---|---|---|
| INV-F01 | 519 | Stock of Goods: Code, Product, SKU/Barcode, UOM, Brand, Quantity, Resv Qty, Created At, Purchase Price, Sale Price; search and sortable headings; filter control | Initial except reservations |
| INV-F02 | 519 | Filter Export, Excel and PDF icons: export authorized filtered records, explicit scope and cost redaction | Initial |
| INV-F03 | 519 | Import Excel and Import History: validated opening or adjustment import with row results and posting references | Initial |
| INV-F04 | 519 | Stock Update: launch controlled adjustment workflow; never overwrite ledger balance | Initial |
| INV-F05 | 520 | Stock Transfer: Add Stock Transfer, search/filter, Code, From Branch, To Branch, Date, Created At, Status, Action; empty state and page size | Future |
| INV-F06 | 521 | Stock Audit: Add Stock Audit, search/filter, Code, Audit By, Audit Date, Status, Action; empty state and page size | Initial |
| INV-F07 | 522 | Stock History: ID, Product Name, SKU/Barcode, Brand, Unit, Quantity, Created At, Type, Narration; search/sort/filter, Excel/PDF icons, Stock Out label and POS order narration | Initial |
| INV-F08 | 04C.3 | Opening stock and supplier receiving with discrepancy accountability | Initial |
| INV-F09 | 04C.5 | Dispositions, linked and direct returns | Initial |
| INV-F10 | 04C.6 | Low stock and valuation | Initial subject to costing approval |
| INV-F11 | 519 | Resv Qty: retain design readiness; hide or label not enabled, never imply active reservations | Future |

Purchase Price column is the catalogue reference price, explicitly labeled; actual valuation is separate. Sale Price is the configured retail price by proposed default; wholesale may be an optional column. Quantity is explicitly labeled saleable; physical and damaged/quarantined balances available separately. Created At is proposed item creation time in overview, movement recording time in history; effective date separately available. History uses readable narration plus structured source link, actor and signed base quantity. Missing SKU/barcode displays a neutral placeholder. Preserve compact tables, search, filter, sortable columns, status indicators, bounded pagination and empty states. Export scope and file formats must be tested; icon meanings inferred from appearance.

## 04C.11 — Change control

Retained all v1.0 functional controls. Added visible reference features and explicit single-branch release boundary. Proposed defaults and all pending policies in 04C.9 remain unapproved; screenshot upload does not approve hidden workflows. Implementation/test status for all feature IDs: not implemented or verified by this revision; existing baseline may be reused after audit. No master or application changes. TS-03 provides proposed contracts; Document 05 architecture remains pending.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-03 reference index](../references/module-03/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
