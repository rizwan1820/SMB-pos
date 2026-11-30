# Product management & pricing

DOCUMENT 04B / VERSION 1.1 / Draft for owner review

## 04B.1 — Scope and baseline

References: Master Product Requirements v2.3, MPR-05, 06, 10, 18–19. Existing product/category CRUD, SKU/barcode, cost/selling prices and archive are retained. Expand rather than replace. All records and settings are tenant-scoped.

## 04B.2 — Product setup

Proposed navigation: Categories & Subcategories, Brands, Units, Attributes & Variants, Tax & Discount Categories, Products, Bulk Price Updates, Import/Export, Barcode Labels. Optional capabilities depend on package and permissions.

Product record: name, description, category/subcategory, brand, SKU, barcode, unit, optional variants, purchase/reference cost, retail price, wholesale price, tax category, discount category, low-stock threshold and status. Attributes are configurable (e.g. size, colour, material); no business-specific fixed categories.

Each sellable variant has its own identity, SKU, barcode, prices and stock tracking. A product without variants remains simple. Archive referenced items rather than delete; archived stock remains visible for reconciliation.

## 04B.3 — Catalogue workflow

Authorized employee creates or edits a product, selects existing or creates permitted master data, sets unit/variant and prices, validates and saves. Search by name, SKU, barcode, category, brand and status; filter and paginate. Stock quantities are derived from inventory movements, not directly editable on the product form. Opening stock uses the inventory workflow.

## 04B.4 — Units and pricing

Support base stock unit and configured purchase/sale units with positive conversion factors (e.g. one box = twelve pieces). Store transaction unit and conversion snapshot. Prevent invalid or ambiguous conversions and changes that reinterpret historical quantities. Quantity precision and rounding require approval.

Retail and wholesale prices are separately configurable. Purchase/reference cost is distinct from actual receipt cost and inventory valuation. Show currency according to business configuration. Authorized staff choose permitted price type; server resolves prices, discounts, taxes and overrides. No client-controlled totals.

Proposed expansion: customer price lists, quantity tiers and promotions. Price precedence, minimum margin, price floor and discount approval policies remain pending. Historical invoices retain original price, tax and discount values.

## 04B.5 — Bulk price updates

Select brand, category, subcategory or specific products; choose purchase/reference, retail or wholesale field; apply fixed amount or percentage change. Preview old/new values, affected variants and exclusions before confirming. Example: Popular \> Ceramics \> retail price +2%. Example is illustrative only.

Validate nonnegative values, precision, currency and permission. Recheck versions at confirmation to prevent stale previews overwriting newer changes. Record batch ID, actor, timestamp, selection, old/new values and approval where required. Controlled reversal is a new audited operation and must not overwrite subsequent changes silently. No historical invoice or posted receipt changes.

## 04B.6 — Import, export and barcodes

Download template, upload catalogue file, map/validate fields, preview errors and duplicates, then explicitly confirm. Proposed initial behavior: reject invalid rows before posting; report row-level errors and retain import history. Define create/update matching rules before implementation; never silently overwrite by ambiguous name. Stock imports are separate authorized inventory operations.

Support barcode lookup and label printing for products/variants; prevent ambiguous active barcode matches within a business. SKU uniqueness is tenant-scoped. Preserve leading zeros. Barcode format, multiple barcodes per unit and printer layouts are pending. Export only authorized tenant data and protect sensitive cost fields.

## 04B.7 — Acceptance criteria

Create simple and variant products; search by SKU/barcode and filter by brand/category. Reject duplicate identifiers under approved uniqueness rules and cross-tenant references. Archive without losing transaction history or stock valuation.

Preview a 2% retail increase on selected products; excluded items and wholesale prices remain unchanged. Reject stale preview and unauthorized changes; verify audit and controlled reversal. Historical bills remain unchanged.

Validate unit conversion and rounding, currency display and server pricing. Reject invalid imports and ambiguous matches; ensure barcode scanning identifies the intended sellable item. Verify package restrictions and cost visibility through direct API calls.

## 04B.8 — Decisions for owner review

Confirm required attributes, whether variants need separate barcodes, purchase/sale unit conversions, wholesale price selection, minimum selling price and discount authority, price rounding, import update rules and barcode printing requirements.

Dependencies: 04A configuration/permissions/entitlements, inventory ledger and costing, financial rules and POS checkout. This draft proposes safeguards and workflows; it does not authorize implementation.


## 04B.9 — Reference reconciliation and additional scope

Source: Module 2.zip, 13 screenshots (507–518 and full-page Add Product). Retain all 04B.1–8 requirements. Single operational branch per 04A v1.1. Reference is functional and visual, not evidence of internal logic.

| Reference | Required visible capability |
|---|---|
| 507–508 | Categories list: code, name, created date, status, edit/delete actions, search/filter, add modal with name and active checkbox; extend to subcategories. |
| 509 | Brands: same listing and add/edit/archive pattern. |
| 510 | Units: code, name, type (package/other specific units), created date, status, actions. |
| 511–512 | Separate Sizes and Colours lists, add, search, filter, pagination, empty state, status and actions; backed by configurable attributes. |
| 513, 517 | Discount Categories: code, name, method, discount, scope, created date, status, actions; consolidate duplicate navigation entries, retain purchase/sale applicability. |
| 514 | Tax Categories: code, name, created date, status, actions, add/search/filter. |
| 515 | Products list: code, name, SKU/barcode, category, brand, quantity, unit, type, purchase and sale price, status, stock action, edit/archive; add product, download template, import products, import history. |
| Full-page Add Product | General and Custom Fields tabs; name/category/brand/UOM required in reference; size/colour optional; inline add selectors; SKU/barcode, threshold, description, purchase pricing calculator, wholesale and sale pricing, separate purchase/sale discounts and taxes, before/after discount tax option, image, active, variants, track inventory, opening stock, Back/Save & Edit/Save. |
| 516 | Stock In/Out modal: product, UOM, current quantity, new quantity, last purchase/retail prices, purchase/sale price inputs, narration, close and submit. |
| 518 | Barcode Generation: product selection, measurement unit, page height/width, label height/width, four margins, custom text, company font size/left offset, product section. Below-fold controls not visible. |

Keep compact searchable tables, purple primary actions, familiar forms and inline master creation. Delete icons map to archive for referenced records. Product image uploads validated and tenant-scoped. Custom fields reuse 04A definitions. Proposed: require category, brand and unit with configurable neutral master values; generate SKU when blank, barcode optional unless scanning is required. Variant and inventory tracking mode locked after creation in ordinary UI, as shown; any future conversion requires controlled migration. Non-stock items do not create stock movements. Opening stock checkbox and quick Stock In/Out launch authorized inventory workflows, never directly edit quantity. Show explicit movement delta and resulting balance; reference's New Quantity semantics are not established. Purchase cost and price updates are separate authorized actions, with independent audit; never silently update prices from stock movement. Tax before/after discount selection must be constrained by applicable fiscal rules. Calculator is a preview, not authority. Save & Edit saves then opens editor; Save returns to listing (proposed). Barcode dimensions must fit page and preserve scan readability; custom text escaped. Exact printer, tax/discount formulas, required attributes, import matching and pricing policies remain pending. No implementation approval implied.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-02 reference index](../references/module-02/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
