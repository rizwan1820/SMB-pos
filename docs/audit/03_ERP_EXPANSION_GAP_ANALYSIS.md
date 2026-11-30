# ERP expansion gap analysis

Audit: 2026-11-26 (Asia/Karachi). Branch main; commit 198a84635ce378bb89b25e4281ea0586732253a3. Static local review, no production access. IMPLEMENTED means complete narrow source capability, not tested or production-ready. Cross-cutting findings apply to all rows.

## Architectural readiness

A: Product/category masters are reusable; add UOM and pricing structure before bulk pricing.
B: Retain signed quantity ledger; unify locking/precision before costing, warehouses and disposition.
C: Receipts supply GRN-like data; purchase orders, supplier bills, verification and settlements require new entities.
D/E: Supplier/customer IDs anchor accounts, but no financial subledgers exist. Allocations precede credit limits, schedules and aging.
F/G: Reuse checkout and linked returns; add snapshots/idempotency before new sale/return modes.
H/I: Payments/refunds are operational records, not double-entry accounting. Accounts, balanced posting, immutable journals, reversals and period locks are absent.
J: Profile/actor fields are reusable; enforce permissions and distinguish operator/receiver/verifier.
K: Retain basic aggregates; financial reports depend on missing ledgers. Delivery requires authorized recipients, outbox, retries and logs.
L: Tenant settings/UUID keys are foundations; commercial operations and integration contracts remain incomplete.

## Supplier scenario 1: revolving credit

NOT_FOUND / STATIC_REVIEW. Supplier contact schema (app/models/supplier.py:12) and receipt cost (app/models/stock_receipt.py:13) provide no credit agreement, payable or allocation. No supplier payment route exists.

Proposed acceptance arithmetic: available = max(1,000,000 - 700,000, 0) = PKR 300,000. Minimum upfront = max(500,000 - 300,000, 0) = PKR 200,000. New payable = 700,000 + 500,000 - 200,000 = PKR 1,000,000. This is not implemented behavior. Owner must define treatment of taxes/freight, disputes, advances and unposted purchases. Credit checking/posting must serialize account consumption across concurrent purchases.

## Supplier scenario 2: installment credit

NOT_FOUND / STATIC_REVIEW. PKR 500,000 invoice less PKR 200,000 upfront leaves PKR 300,000. At PKR 20,000 weekly, 15 installments; at PKR 30,000, 10, assuming no fees or changes. Owner decides starting date, due day, allocation priority, arrears treatment and whether later purchases join the agreement. Schedules are plans; payable derives from posted invoices, credits and allocations. New purchases need independent traceable liabilities, not overwriting a balance.

## Matrix conventions

Each original feature bullet is retained and individually assessed. Compound bullets are PARTIAL if any material portion is absent. Numeric supplier example lines are assessed as scenarios, not counted as features. Seven payment/voucher prose capabilities and one additional backend-only association are counted. Missing-feature citations identify adjacent inspected foundations, not implementations. BUILD is advisory, not authorization.

## Section A

### ERP-A-01 - Categories and subcategories

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: app/services/product_service.py:12; app/services/category_service.py:8
- Database: app/models/product.py:13; app/models/category.py:12
- Gap / impact: Flat categories only; no hierarchy.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-02 - Brands and manufacturers

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: NOT_FOUND; adjacent source inspected: app/services/product_service.py:12; app/services/category_service.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/product.py:13; app/models/category.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-03 - Sizes, colours, variants, and custom fields

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: NOT_FOUND; adjacent source inspected: app/services/product_service.py:12; app/services/category_service.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/product.py:13; app/models/category.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-04 - Units of measurement and unit conversions

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: NOT_FOUND; adjacent source inspected: app/services/product_service.py:12; app/services/category_service.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/product.py:13; app/models/category.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-05 - Purchase, wholesale, and retail prices

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: app/services/product_service.py:12; app/services/category_service.py:8
- Database: app/models/product.py:13; app/models/category.py:12
- Gap / impact: Cost/selling prices exist; no wholesale price lists.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-06 - Barcode generation and scanning

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: app/services/product_service.py:12; app/services/category_service.py:8
- Database: app/models/product.py:13; app/models/category.py:12
- Gap / impact: Barcode field only; generation/scanning absent.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-07 - Bulk product import and export

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: NOT_FOUND; adjacent source inspected: app/services/product_service.py:12; app/services/category_service.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/product.py:13; app/models/category.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-08 - Bulk price updates by brand, category, subcategory, or selected products

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: NOT_FOUND; adjacent source inspected: app/services/product_service.py:12; app/services/category_service.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/product.py:13; app/models/category.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-09 - Percentage and fixed-amount price changes

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: NOT_FOUND; adjacent source inspected: app/services/product_service.py:12; app/services/category_service.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/product.py:13; app/models/category.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-10 - Price change previews and history

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: NOT_FOUND; adjacent source inspected: app/services/product_service.py:12; app/services/category_service.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/product.py:13; app/models/category.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-11 - Historical invoice price preservation

**IMPLEMENTED / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: app/services/product_service.py:12; app/services/category_service.py:8
- Database: app/models/product.py:13; app/models/category.py:12
- Gap / impact: Order-item monetary snapshots preserve price; identity/currency gap remains (S05).
- Dependencies: Product identity, UOM and pricing policy

### ERP-A-12 - Customer-specific and quantity-based pricing

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: NOT_FOUND; adjacent source inspected: app/services/product_service.py:12; app/services/category_service.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/product.py:13; app/models/category.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Product identity, UOM and pricing policy

## Section B

### ERP-B-01 - Transaction-based inventory ledger

**IMPLEMENTED / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Signed movement-derived stock; strengthen transaction references.
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-02 - Configurable low-stock thresholds

**IMPLEMENTED / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Per-product threshold configured and compared with derived stock.
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-03 - Reorder levels and replenishment recommendations

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: NOT_FOUND; adjacent source inspected: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: NOT_FOUND; adjacent schema inspected: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-04 - Stock counting and physical inventory audits

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: NOT_FOUND; adjacent source inspected: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: NOT_FOUND; adjacent schema inspected: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-05 - Stock discrepancy detection

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: NOT_FOUND; adjacent source inspected: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: NOT_FOUND; adjacent schema inspected: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-06 - Damaged and quarantined inventory

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Damage/loss deductions; no quarantined balance.
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-07 - Negative stock prevention

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Checkout locks products; adjustments do not (S03).
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-08 - Stock valuation and costing

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Current stock x editable cost only; no valuation layers or COGS.
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-09 - Multiple warehouses and stock transfers

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: NOT_FOUND; adjacent source inspected: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: NOT_FOUND; adjacent schema inspected: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-10 - Batch, serial number, and expiry tracking

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: NOT_FOUND; adjacent source inspected: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: NOT_FOUND; adjacent schema inspected: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Consistent inventory locks, precision and disposition

### ERP-B-11 - Stock movement employee attribution

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: inventory | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Movement created_by retained; employee not exposed by movement views.
- Dependencies: Consistent inventory locks, precision and disposition

## Section C

### ERP-C-01 - Direct purchases

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: Receipt/stock/cost recording; no purchase payable or settlement.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-02 - Purchase orders

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: NOT_FOUND; adjacent source inspected: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: NOT_FOUND; adjacent schema inspected: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-03 - Supplier invoices

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: Free-text receipt reference; no supplier invoice entity.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-04 - Goods Received Notes (GRN)

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: GRN-like receipt header/items; no verification/approval lifecycle.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-05 - Supplier invoice and physical stock verification

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: NOT_FOUND; adjacent source inspected: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: NOT_FOUND; adjacent schema inspected: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-06 - Partial receiving

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: Separate receipts possible; no outstanding PO quantity tracking.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-07 - Purchase returns and Goods Return Notes

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: NOT_FOUND; adjacent source inspected: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: NOT_FOUND; adjacent schema inspected: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-08 - Duplicate supplier invoice detection

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: NOT_FOUND; adjacent source inspected: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: NOT_FOUND; adjacent schema inspected: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-09 - Supplier invoice attachments

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: NOT_FOUND; adjacent source inspected: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: NOT_FOUND; adjacent schema inspected: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-10 - Purchase cost history

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: Receipt unit costs retained; no dedicated cost-history view or costing update.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-11 - Purchase approvals

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: NOT_FOUND; adjacent source inspected: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: NOT_FOUND; adjacent schema inspected: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-12 - Purchase taxes and discounts

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: NOT_FOUND; adjacent source inspected: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: NOT_FOUND; adjacent schema inspected: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

### ERP-C-13 - Upfront and partial payments

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: receiving | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: NOT_FOUND; adjacent source inspected: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: NOT_FOUND; adjacent schema inspected: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier/product masters, receipt posting and purchase documents

## Section D

### ERP-D-01 - Supplier financial ledgers

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-02 - Opening balances

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-03 - Credit agreements and limits

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-04 - Outstanding payable and available credit calculations

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-05 - Recurring payment schedules

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-06 - Partial and full payments

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-07 - Additional purchases during repayment

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-08 - Supplier advances

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-09 - Invoice payment allocation

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-10 - Supplier settlements

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-11 - Supplier refunds

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-12 - Purchase return credits

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-13 - Due dates and overdue payments

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-14 - Supplier statements

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-15 - Payables aging reports

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-16 - Credit utilization warnings

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

### ERP-D-17 - Account reconciliation

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: suppliers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/suppliers/page.tsx:44
- Backend: NOT_FOUND; adjacent source inspected: app/services/supplier_service.py:22
- Database: NOT_FOUND; adjacent schema inspected: app/models/supplier.py:12
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Supplier invoices, payable subledger, allocations and credit policy

## Section E

### ERP-E-01 - Customer credit sales

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-02 - Partial payment during checkout

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-03 - Opening balances

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-04 - Customer credit limits

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-05 - Outstanding balances

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-06 - Subsequent payment collection

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-07 - Payments against multiple invoices

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-08 - Advance payments and deposits

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-09 - Customer settlements

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-10 - Customer refunds

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: app/services/customer_service.py:97
- Database: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: Sale-return refund only; independent account refund absent.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-11 - Due dates and overdue balances

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-12 - Customer account ledgers

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-13 - Customer statements

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-14 - Receivables aging reports

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-15 - Site/project references

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

### ERP-E-16 - Payment reminders

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: customers | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: NOT_FOUND; adjacent source inspected: app/services/customer_service.py:97
- Database: NOT_FOUND; adjacent schema inspected: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Sales invoices, receivable subledger, allocations and credit policy

## Section F

### ERP-F-01 - Keyboard-first checkout

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Native controls focusable; no operational keyboard workflow.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-02 - Predictable keyboard focus and shortcuts

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:198; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: No shortcut map or focus management.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-03 - Barcode scanner compatibility

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:198; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Name/SKU search only; no barcode matching or scan-to-add.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-04 - Retail and wholesale pricing

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Single selling price; wholesale tiers absent.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-05 - Unit selection

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:198; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-06 - Split payments

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:198; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-07 - Credit sales

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:198; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-08 - Held and resumed sales

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:198; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-09 - Awaiting POS payments

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:198; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-10 - Quotations and sales orders

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:198; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-11 - Advanced invoice search by bill number, customer, phone, date, product, payment status, cashier, and site/project reference

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Invoice/order/customer-name/date filters only; remaining filters absent.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-12 - Invoice printing and sharing

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Print/PDF present; sharing workflow absent.
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

### ERP-F-13 - Historical transaction integrity

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: pos | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Monetary snapshots exist; identities/currency mutable, reversal framework absent (S05).
- Dependencies: Pricing/UOM, session-safe cache, idempotency and AR

## Section G

### ERP-G-01 - Existing invoice-linked returns

**IMPLEMENTED / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Completed order-linked returns with associated invoice.
- Dependencies: Return posting, disposition, refund allocation and approvals

### ERP-G-02 - Direct/unreferenced stock returns involving multiple products

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: NOT_FOUND; adjacent source inspected: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: NOT_FOUND; adjacent schema inspected: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Return posting, disposition, refund allocation and approvals

### ERP-G-03 - Optional customer and reference information

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Customer inherited from order; refund reference available; direct-return context absent.
- Dependencies: Return posting, disposition, refund allocation and approvals

### ERP-G-04 - Return reasons and stock disposition

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Reason and return-wide restock boolean only.
- Dependencies: Return posting, disposition, refund allocation and approvals

### ERP-G-05 - Saleable, damaged, and quarantined stock

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Restock Yes/No; no per-item disposition balances.
- Dependencies: Return posting, disposition, refund allocation and approvals

### ERP-G-06 - Stock-only returns without automatic financial refunds

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: NOT_FOUND; adjacent source inspected: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: NOT_FOUND; adjacent schema inspected: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Return posting, disposition, refund allocation and approvals

### ERP-G-07 - Duplicate restocking prevention

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Order lock/cumulative cap prevent over-return; valid partial replay can duplicate (S04).
- Dependencies: Return posting, disposition, refund allocation and approvals

### ERP-G-08 - Purchase returns

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: NOT_FOUND; adjacent source inspected: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: NOT_FOUND; adjacent schema inspected: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Return posting, disposition, refund allocation and approvals

### ERP-G-09 - Customer refunds and account credits

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Return refunds exist; account credits absent.
- Dependencies: Return posting, disposition, refund allocation and approvals

### ERP-G-10 - Approval controls

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: returns | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: NOT_FOUND; adjacent source inspected: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: NOT_FOUND; adjacent schema inspected: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Return posting, disposition, refund allocation and approvals

## Section H

### ERP-H-01 - Related invoice or account

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Order-linked payment, invoice indirect; no account payment.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-02 - Amount

**IMPLEMENTED / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Full checkout amount persisted; no general payment entry.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-03 - Payment date and time

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: created_at records entry time; no separate effective date.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-04 - Payment method

**IMPLEMENTED / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Cash/card/other request enums.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-05 - Payment reference

**IMPLEMENTED / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Optional sale/refund reference.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-06 - Actual payer and recipient

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/schemas/order.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-07 - Employee who recorded the payment

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Actor inferred from order/return; no direct payment recorded_by.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-08 - Comments and notes

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/schemas/order.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-09 - Remaining outstanding balance

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/schemas/order.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-10 - Payment allocations

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/schemas/order.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-11 - Reversal and correction history

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/schemas/order.py:8
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-12 - Incoming payments

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Checkout payment / sale-return refund only; general account payment, vouchers and allocations absent.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-13 - Outgoing payments

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Checkout payment / sale-return refund only; general account payment, vouchers and allocations absent.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-14 - Receive vouchers

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Checkout payment / sale-return refund only; general account payment, vouchers and allocations absent.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-15 - Payment vouchers

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Checkout payment / sale-return refund only; general account payment, vouchers and allocations absent.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-16 - Journal vouchers

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Checkout payment / sale-return refund only; general account payment, vouchers and allocations absent.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-17 - Unallocated payments

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Checkout payment / sale-return refund only; general account payment, vouchers and allocations absent.
- Dependencies: AR/AP, cash accounts, allocations and reversals

### ERP-H-18 - Payment reconciliation

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: payments | Risk: MEDIUM | Action: BUILD

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Checkout payment / sale-return refund only; general account payment, vouchers and allocations absent.
- Dependencies: AR/AP, cash accounts, allocations and reversals

## Section I

### ERP-I-01 - Expenses and expense categories

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-02 - Cash and bank accounts

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-03 - Cash register opening and closing

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-04 - Cashier shifts

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-05 - Cash deposits and withdrawals

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-06 - Expected versus actual cash

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-07 - Cash shortage and excess records

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-08 - Chart of accounts

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-09 - Financial years and period locking

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-10 - General ledger readiness

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-11 - Gross profit calculation

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-12 - Profit and loss reporting

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

### ERP-I-13 - Balance sheet readiness

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: accounting | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/components/ui/app-sidebar.tsx:35
- Backend: NOT_FOUND; adjacent source inspected: app/services/order_service.py:446; app/services/stock_receipt_service.py:37
- Database: NOT_FOUND; adjacent schema inspected: app/models/payment.py:13; app/models/stock_receipt.py:13
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Chart of accounts, balanced journals and fiscal periods

## Section J

### ERP-J-01 - Individual employee profiles

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Name/business/role/status profile; richer employee record absent.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-02 - Roles and granular permissions

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Permission tables exist; checker unused and seeds absent (S02).
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-03 - Employee transaction attribution

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Order/return/movement/receipt actors; no full payment/master-data history.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-04 - Before/after change history

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: NOT_FOUND; adjacent source inspected: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: NOT_FOUND; adjacent schema inspected: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-05 - Stock receiving accountability

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Receipt operator captured; receiver/verifier separation absent.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-06 - Physical stock receiver versus system entry operator

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: NOT_FOUND; adjacent source inspected: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: NOT_FOUND; adjacent schema inspected: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-07 - Independent stock verification

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: NOT_FOUND; adjacent source inspected: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: NOT_FOUND; adjacent schema inspected: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-08 - Approval of discrepancies

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: NOT_FOUND; adjacent source inspected: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: NOT_FOUND; adjacent schema inspected: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-09 - Financial correction approvals

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: NOT_FOUND; adjacent source inspected: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: NOT_FOUND; adjacent schema inspected: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-10 - Price change approvals

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: NOT_FOUND; adjacent source inspected: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: NOT_FOUND; adjacent schema inspected: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-11 - Employee activity reports

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: NOT_FOUND; adjacent source inspected: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: NOT_FOUND; adjacent schema inspected: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-12 - Prevention of unauthorized deletion

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Archive and no transaction-delete API; no granular permissions or DB immutability.
- Dependencies: Permissions, actor identity and immutable change events

### ERP-J-13 - Business-specific approval rules

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: users | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: NOT_FOUND; adjacent source inspected: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: NOT_FOUND; adjacent schema inspected: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Permissions, actor identity and immutable change events

## Section K

### ERP-K-01 - Daily sales

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Sales report present; UTC rather than Pakistan day boundaries (S11).
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-02 - Paid sales versus credit sales

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-03 - Customer credit issued

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-04 - Customer credit collected

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-05 - Supplier credit received

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-06 - Supplier payments

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-07 - Daily expenses

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-08 - Gross profit

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-09 - Outstanding customer balances

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-10 - Outstanding supplier balances

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-11 - Stock received

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Receipt/movement history; no daily receiving aggregate report.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-12 - Inventory discrepancies

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-13 - Employee activity

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-14 - Low-stock and replenishment alerts

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Low-stock lists/counts only; no replenishment/delivered alerts.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-15 - Credit limit alerts

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-16 - Upcoming and overdue payment alerts

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-17 - Customer and owner transaction notifications

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-18 - Scheduled daily management summaries

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-19 - Configurable authorized recipients

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-20 - WhatsApp and email delivery

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-21 - Notification delivery logs and retries

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-22 - Favourite reports

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

### ERP-K-23 - Report exports

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: reports | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: NOT_FOUND; adjacent source inspected: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: NOT_FOUND; adjacent schema inspected: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Reliable ledgers, business timezone, outbox and recipients

## Section L

### ERP-L-01 - Multi-business configuration

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/next.config.ts:3; frontend/package.json:5
- Backend: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: migrations/env.py:71
- Gap / impact: Tenant settings present; role/onboarding provisioning incomplete.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-02 - Business-specific feature flags

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/next.config.ts:3; frontend/package.json:5
- Backend: NOT_FOUND; adjacent source inspected: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: NOT_FOUND; adjacent schema inspected: migrations/env.py:71
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-03 - Branch and warehouse readiness

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/next.config.ts:3; frontend/package.json:5
- Backend: NOT_FOUND; adjacent source inspected: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: NOT_FOUND; adjacent schema inspected: migrations/env.py:71
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-04 - Printing templates

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/next.config.ts:3; frontend/package.json:5
- Backend: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: migrations/env.py:71
- Gap / impact: Fixed ReportLab/browser layouts only.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-05 - Document numbering

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/next.config.ts:3; frontend/package.json:5
- Backend: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: migrations/env.py:71
- Gap / impact: Invoice prefix/sequence only; rollover risk, no unified numbering (S13).
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-06 - Configurable taxes and currencies

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/next.config.ts:3; frontend/package.json:5
- Backend: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: migrations/env.py:71
- Gap / impact: Settings saved; currency not used consistently and tax default applied in frontend.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-07 - Configurable payment methods

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/next.config.ts:3; frontend/package.json:5
- Backend: NOT_FOUND; adjacent source inspected: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: NOT_FOUND; adjacent schema inspected: migrations/env.py:71
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-08 - Data import history

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/next.config.ts:3; frontend/package.json:5
- Backend: NOT_FOUND; adjacent source inspected: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: NOT_FOUND; adjacent schema inspected: migrations/env.py:71
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-09 - Data export

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/next.config.ts:3; frontend/package.json:5
- Backend: NOT_FOUND; adjacent source inspected: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: NOT_FOUND; adjacent schema inspected: migrations/env.py:71
- Gap / impact: No implementation identified across inspected frontend, routes, services, schemas, models and migrations.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-10 - Backup and recovery

**UNVERIFIED / RUNTIME_VERIFICATION_REQUIRED** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: VERIFY

- Frontend: frontend/next.config.ts:3; frontend/package.json:5
- Backend: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: migrations/env.py:71
- Gap / impact: No restore runbook; provider backup configuration not inspected.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-11 - Monitoring and error logging

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/next.config.ts:3; frontend/package.json:5
- Backend: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: migrations/env.py:71
- Gap / impact: Framework errors/logs only; structured monitoring/alerts absent.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-12 - API integration readiness

**PARTIAL / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/next.config.ts:3; frontend/package.json:5
- Backend: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: migrations/env.py:71
- Gap / impact: FastAPI and bearer/cookie auth reusable; versioning, integration credentials, webhooks and paging absent.
- Dependencies: Tenant controls, document snapshots and operations

### ERP-L-13 - FBR integration readiness for a future phase only

**NOT_FOUND / STATIC_REVIEW** | Origin: EXPANSION | Module: operations | Risk: MEDIUM | Action: DEFER

- Frontend: NOT_FOUND; adjacent source inspected: frontend/next.config.ts:3; frontend/package.json:5
- Backend: NOT_FOUND; adjacent source inspected: app/main.py:10; app/database/connection.py:21; README.md:5
- Database: NOT_FOUND; adjacent schema inspected: migrations/env.py:71
- Gap / impact: No FBR connector/fiscal document contract; future phase only.
- Dependencies: Tenant controls, document snapshots and operations

## Additional reusable capability
### SUP-EXTRA-01 - Product-supplier association management

**BACKEND_ONLY / STATIC_REVIEW** | Origin: EXPANSION | Module: products | Risk: LOW | Action: BUILD

- Frontend: NOT_FOUND; frontend/app/(app)/products/_lib/product-api.ts:76
- Backend: app/routes/products.py:64; app/services/product_service.py:188
- Database: app/models/product_supplier.py:11
- Gap / impact: Assign/list endpoints exist; corresponding UI not found.
- Dependencies: Product/supplier screens
