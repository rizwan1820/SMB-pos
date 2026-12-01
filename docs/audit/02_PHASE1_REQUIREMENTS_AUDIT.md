# Phase 1 requirements audit

Audit: 2026-11-26 (Asia/Karachi). Branch main; commit 198a84635ce378bb89b25e4281ea0586732253a3. Static local review, no production access. IMPLEMENTED means complete narrow source capability, not tested or production-ready. Cross-cutting findings apply to all rows.

## Baseline and method

Original seven-page POS_Inventory_MVP_Requirements_Scope_of_Work.pdf found at repository root; locally extracted with installed pypdf. Page 6 defines milestones below. Text extraction is sufficient for scope mapping; no PDF visual-layout claims are made. The supplied PH1 IDs provide traceability; paired headings are split between IDs. One original bullet is one assessment, including compound field lists. No arbitrary completion percentage is assigned.

Phase 1 acceptance is not established: granular permissions, barcode scanning, historical identity preservation and isolated workflow tests remain unresolved. AP/AR, procurement approvals, warehouses, accounting and AI were excluded from Phase 1 and are not classified as original failures.

## Milestones (original scope page 6)

| Milestone | Status | Verification and rationale |
|---|---|---|
| M1 Platform Foundation | PARTIAL | STATIC_REVIEW: auth/admin/tenant filters present; role provisioning, permissions and cache isolation unresolved. |
| M2 Product Foundation | IMPLEMENTED | STATIC_REVIEW: categories/products/suppliers/search/filter/archive. Barcode storage does not imply scanning. |
| M3 Inventory | PARTIAL | STATIC_REVIEW: signed ledger present; adjustment race and weak transaction references. |
| M4 Customers | IMPLEMENTED | STATIC_REVIEW: walk-in/registered, profile and derived purchase/return history. |
| M5 POS | PARTIAL | STATIC_REVIEW: atomic checkout/payment; scanning and idempotency gaps. |
| M6 Invoices | PARTIAL | STATIC_REVIEW: generation/search/print/PDF; identity/currency snapshots missing. |
| M7 Returns & Refunds | IMPLEMENTED | STATIC_REVIEW: full/partial linked returns and restock/refund; permission/idempotency findings still apply. |
| M8 Dashboard & Reports | PARTIAL | STATIC_REVIEW: requested reports exist; UTC days and USD presentation need correction for intended business. |
| M9 MVP Completion | PARTIAL | NOT_TESTED for functional acceptance; syntax/lint checks do not replace permission/isolation/E2E suites. |

## Non-negotiable rules

Tenant isolation: filters observed, but session cache and database constraints need improvement/verification. Inventory traceability: signed movement history is reusable; sale/return links and concurrent adjustment consistency need improvement. Financial history: amounts frozen, printed identities/currency remain mutable. See S01-S09 in document 06.

## Individual requirements

### PH1-01.01 - Secure platform administrator authentication

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: platform | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/admin/businesses/page.tsx:46
- Backend: app/routes/businesses.py:16; app/auth/dependencies.py:80; app/services/business_service.py:26
- Database: app/models/business.py:12; app/models/profile.py:49
- Gap / impact: Authentication exists; session lifecycle and cookie/CSRF deployment need verification (S07).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-01.02 - Create and view businesses

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: platform | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/admin/businesses/page.tsx:46
- Backend: app/routes/businesses.py:16; app/auth/dependencies.py:80; app/services/business_service.py:26
- Database: app/models/business.py:12; app/models/profile.py:49
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-01.03 - Activate and deactivate businesses

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: platform | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/admin/businesses/page.tsx:46
- Backend: app/routes/businesses.py:16; app/auth/dependencies.py:80; app/services/business_service.py:26
- Database: app/models/business.py:12; app/models/profile.py:49
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-01.04 - View business information and associated users

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: platform | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/admin/businesses/page.tsx:46
- Backend: app/routes/businesses.py:16; app/auth/dependencies.py:80; app/services/business_service.py:26
- Database: app/models/business.py:12; app/models/profile.py:49
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-02.01 - Every business-owned record is associated with the correct business

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: tenant | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/components/query-provider.tsx:6; frontend/app/(app)/layout.tsx:27
- Backend: app/auth/dependencies.py:13; app/services/product_service.py:21; app/services/order_service.py:198
- Database: app/models/profile.py:31; app/models/order_item.py:24; app/models/product.py:21
- Gap / impact: Child ownership is inherited; no composite tenant foreign keys. Deployed integrity unverified (S08).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-02.02 - Backend operations enforce tenant ownership

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: tenant | Risk: LOW | Action: RETAIN

- Frontend: frontend/components/query-provider.tsx:6; frontend/app/(app)/layout.tsx:27
- Backend: app/auth/dependencies.py:13; app/services/product_service.py:21; app/services/order_service.py:198
- Database: app/models/profile.py:31; app/models/order_item.py:24; app/models/product.py:21
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-02.03 - Products, customers, suppliers, orders, invoices, inventory, users, reports, and settings are isolated

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: tenant | Risk: CRITICAL | Action: IMPROVE

- Frontend: frontend/components/query-provider.tsx:6; frontend/app/(app)/layout.tsx:27
- Backend: app/auth/dependencies.py:13; app/services/product_service.py:21; app/services/order_service.py:198
- Database: app/models/profile.py:31; app/models/order_item.py:24; app/models/product.py:21
- Gap / impact: Backend filters exist; shared QueryClient cache can outlive tenant logout/login (S01).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-02.04 - Manipulating record IDs must not expose another tenant's data

**UNVERIFIED / RUNTIME_VERIFICATION_REQUIRED** | Origin: PHASE1 | Module: tenant | Risk: HIGH | Action: VERIFY

- Frontend: frontend/components/query-provider.tsx:6; frontend/app/(app)/layout.tsx:27
- Backend: app/auth/dependencies.py:13; app/services/product_service.py:21; app/services/order_service.py:198
- Database: app/models/profile.py:31; app/models/order_item.py:24; app/models/product.py:21
- Gap / impact: ID checks observed; no two-tenant runtime tests or deployed RLS evidence.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-03.01 - Platform and business user authentication

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: users | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Login/me exist; refresh cookie has no refresh flow, logout does not revoke tokens (S07).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-03.02 - Multiple users per business

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: users | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-04.03 - Owner/Admin, Manager, Cashier, and Inventory Manager roles

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: users | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Role schema/API exists; no predefined role/permission seeds or owner bootstrap.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-04.04 - Operation-level permission enforcement

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: users | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Permission checker exists but business routes never invoke it (S02).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-04.05 - Backend authorization, not only frontend visibility controls

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: users | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/login/page.tsx:32; frontend/app/(app)/settings/users/page.tsx:92
- Backend: app/routes/users.py:16; app/services/user_service.py:27; app/auth/permissions.py:10
- Database: app/models/profile.py:12; app/models/role.py:11; app/models/role_permission.py:10
- Gap / impact: Platform admin guard exists; granular business operation checks absent (S02).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-05.01 - Product creation, viewing, editing, searching, filtering, and archiving

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: products | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: app/services/product_service.py:12; app/services/category_service.py:8
- Database: app/models/product.py:13; app/models/category.py:12
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-06.02 - Product categories

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: products | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: app/services/product_service.py:12; app/services/category_service.py:8
- Database: app/models/product.py:13; app/models/category.py:12
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-05.03 - Name, SKU, barcode, category, cost price, selling price, tax rate, status, current stock, and low-stock threshold

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: products | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: app/services/product_service.py:12; app/services/category_service.py:8
- Database: app/models/product.py:13; app/models/category.py:12
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-05.04 - Historical transaction references remain valid after product archiving

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: products | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/products/page.tsx:62; frontend/app/(app)/products/_components/product-form-dialog.tsx:117
- Backend: app/services/product_service.py:12; app/services/category_service.py:8
- Database: app/models/product.py:13; app/models/category.py:12
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-07.01 - Supplier name, phone, email, address, notes, and status

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: suppliers | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/suppliers/page.tsx:44
- Backend: app/services/supplier_service.py:22
- Database: app/models/supplier.py:12
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-08.02 - Supplier-linked stock receipts

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: receiving | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-08.03 - Receipt date, products, quantities, and costs

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: receiving | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-08.04 - Automatic stock increases and inventory movement records

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: receiving | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/receipts/page.tsx:48; frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125
- Backend: app/services/stock_receipt_service.py:37; app/routes/inventory.py:43
- Database: app/models/stock_receipt.py:13; app/models/stock_receipt_item.py:13; app/models/inventory_movement.py:68
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-09.01 - Opening stock

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-09.02 - Stock received and purchased

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-09.03 - Stock sold

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-09.04 - Stock returned

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-09.05 - Stock adjustments in and out

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Negative-stock check exists; adjustment does not lock product (S03).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-09.06 - Damaged and lost stock

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-09.07 - Current stock

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-09.08 - Low-stock detection

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-10.09 - Inventory movement history

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-10.10 - Movement type, product, business, quantity change, related transaction, responsible user, timestamp, and notes

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: inventory | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/inventory/page.tsx:47; frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50
- Backend: app/services/inventory_service.py:13; app/services/inventory_service.py:209
- Database: app/models/inventory_movement.py:13; app/models/product.py:69
- Gap / impact: Actor stored; sale/return reference free-text, movement UI omits actor (S09).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-11.01 - Product search and barcode scanning

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Name/SKU search works; stored barcode is not searched, scan handler absent.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-11.02 - Cart management

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-11.03 - Quantity updates and item removal

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-11.04 - Walk-in and registered customer sales

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-11.05 - Discounts and taxes

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-12.06 - Checkout

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Atomic checkout present; durable idempotency key absent (S04).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-12.07 - Order and order item creation

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-12.08 - Automatic inventory reduction

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-12.09 - SALE inventory movements

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-12.10 - Coordinated creation of payment and invoice records

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: pos | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/page.tsx:35; frontend/app/(app)/pos/_components/product-picker.tsx:25
- Backend: app/services/order_service.py:198; app/schemas/order.py:14
- Database: app/models/order.py:13; app/models/order_item.py:12; app/models/payment.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-13.01 - Cash, Card, and Other payment methods

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: payments | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-13.02 - Payment amount, method, status, and optional reference

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: payments | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/pos/_components/cart-panel.tsx:169
- Backend: app/services/order_service.py:446; app/schemas/order.py:8
- Database: app/models/payment.py:13; app/models/refund.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-14.01 - Automatic invoice generation

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: invoices | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/invoices/page.tsx:112; frontend/app/(app)/invoices/[invoice_id]/page.tsx:235
- Backend: app/services/invoice_service.py:42; app/services/invoice_service.py:133; app/services/order_service.py:28
- Database: app/models/invoice.py:12; app/models/order_item.py:41
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-14.02 - Invoice search and filtering

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: invoices | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/invoices/page.tsx:112; frontend/app/(app)/invoices/[invoice_id]/page.tsx:235
- Backend: app/services/invoice_service.py:42; app/services/invoice_service.py:133; app/services/order_service.py:28
- Database: app/models/invoice.py:12; app/models/order_item.py:41
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-14.03 - Order and customer association

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: invoices | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/invoices/page.tsx:112; frontend/app/(app)/invoices/[invoice_id]/page.tsx:235
- Backend: app/services/invoice_service.py:42; app/services/invoice_service.py:133; app/services/order_service.py:28
- Database: app/models/invoice.py:12; app/models/order_item.py:41
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-14.04 - Printing and PDF downloads

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: invoices | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/invoices/page.tsx:112; frontend/app/(app)/invoices/[invoice_id]/page.tsx:235
- Backend: app/services/invoice_service.py:42; app/services/invoice_service.py:133; app/services/order_service.py:28
- Database: app/models/invoice.py:12; app/models/order_item.py:41
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-14.05 - Configurable business identity and invoice prefix

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: invoices | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/invoices/page.tsx:112; frontend/app/(app)/invoices/[invoice_id]/page.tsx:235
- Backend: app/services/invoice_service.py:42; app/services/invoice_service.py:133; app/services/order_service.py:28
- Database: app/models/invoice.py:12; app/models/order_item.py:41
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-14.06 - Historical invoice integrity

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: invoices | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/app/(app)/invoices/page.tsx:112; frontend/app/(app)/invoices/[invoice_id]/page.tsx:235
- Backend: app/services/invoice_service.py:42; app/services/invoice_service.py:133; app/services/order_service.py:28
- Database: app/models/invoice.py:12; app/models/order_item.py:41
- Gap / impact: Amounts frozen; product/customer/business identities and currency remain live (S05).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-15.01 - Returns against completed invoices/orders

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: returns | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-15.02 - Full and partial returns

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: returns | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-15.03 - Returned quantity and reason

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: returns | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-15.04 - Refund amount and method

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: returns | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-15.05 - Return and refund history

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: returns | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-15.06 - Restock Yes/No decision

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: returns | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-15.07 - Automatic inventory correction where appropriate

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: returns | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/returns/page.tsx:60; frontend/app/(app)/returns/_components/return-create-panel.tsx:72
- Backend: app/services/return_service.py:273; app/schemas/return_schema.py:19
- Database: app/models/return.py:22; app/models/return_item.py:12; app/models/refund.py:13
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-16.01 - Walk-in and registered customers

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: customers | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: app/services/customer_service.py:97
- Database: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-16.02 - Name, phone, email, customer type, and notes

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: customers | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: app/services/customer_service.py:97
- Database: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-16.03 - Purchase history

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: customers | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: app/services/customer_service.py:97
- Database: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-16.04 - Total orders, total purchases, last purchase, and returns

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: customers | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: app/services/customer_service.py:97
- Database: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-16.05 - Transaction-derived customer statistics

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: customers | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/customers/page.tsx:55; frontend/app/(app)/customers/[customer_id]/page.tsx:55
- Backend: app/services/customer_service.py:97
- Database: app/models/customer.py:12; app/models/order.py:42
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-17.01 - Today, Yesterday, This Week, This Month, This Year, and Custom Date Range filters

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-17.02 - Total sales

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-17.03 - Number of orders

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-17.04 - Products sold

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-17.05 - Returns and refunds

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-17.06 - Average order value

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-17.07 - Low-stock count

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-18.08 - Sales trends

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-18.09 - Top-selling products

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-18.10 - Sales by customer

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-18.11 - Sales by payment method

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-18.12 - Inventory status

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-18.13 - Low-stock products

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-18.14 - Inventory movement history

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-18.15 - Basic inventory valuation

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: reports | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/reports/page.tsx:75; frontend/app/(app)/dashboard/page.tsx:39
- Backend: app/services/report_service.py:30; app/services/report_service.py:140; app/services/report_service.py:541
- Database: app/models/order.py:48; app/models/refund.py:53; app/models/inventory_movement.py:53
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-19.01 - Business name and logo

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: settings | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/settings/page.tsx:203
- Backend: app/services/business_service.py:173; app/schemas/business.py:37
- Database: app/models/business.py:26
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-19.02 - Address, phone, and email

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: settings | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/settings/page.tsx:203
- Backend: app/services/business_service.py:173; app/schemas/business.py:37
- Database: app/models/business.py:26
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-19.03 - Currency

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: settings | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/app/(app)/settings/page.tsx:203
- Backend: app/services/business_service.py:173; app/schemas/business.py:37
- Database: app/models/business.py:26
- Gap / impact: Currency saved; POS/products/orders/returns/reports still format USD (S11).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-19.04 - Basic tax configuration

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: settings | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/settings/page.tsx:203
- Backend: app/services/business_service.py:173; app/schemas/business.py:37
- Database: app/models/business.py:26
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-19.05 - Invoice prefix

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: settings | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/settings/page.tsx:203
- Backend: app/services/business_service.py:173; app/schemas/business.py:37
- Database: app/models/business.py:26
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-19.06 - Receipt and invoice business details

**IMPLEMENTED / STATIC_REVIEW** | Origin: PHASE1 | Module: settings | Risk: LOW | Action: RETAIN

- Frontend: frontend/app/(app)/settings/page.tsx:203
- Backend: app/services/business_service.py:173; app/schemas/business.py:37
- Database: app/models/business.py:26
- Gap / impact: Complete narrow source path found; runtime and cross-cutting authorization verification required.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-20.01 - Input validation

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: testing | Risk: HIGH | Action: IMPROVE

- Frontend: frontend/package.json:5; frontend/eslint.config.mjs:1
- Backend: test_llm.py:10; app/main.py:10; app/schemas/order.py:14
- Database: migrations/env.py:71
- Gap / impact: Decimal scale, upper bounds, status enums and nullable update validation inconsistent (S06).
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-20.02 - Permission tests

**NOT_FOUND / STATIC_REVIEW** | Origin: PHASE1 | Module: testing | Risk: HIGH | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/package.json:5; frontend/eslint.config.mjs:1
- Backend: NOT_FOUND; adjacent source inspected: test_llm.py:10; app/main.py:10; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: migrations/env.py:71
- Gap / impact: No permission test suite identified.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-20.03 - Tenant-isolation tests

**NOT_FOUND / STATIC_REVIEW** | Origin: PHASE1 | Module: testing | Risk: HIGH | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/package.json:5; frontend/eslint.config.mjs:1
- Backend: NOT_FOUND; adjacent source inspected: test_llm.py:10; app/main.py:10; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: migrations/env.py:71
- Gap / impact: No tenant-isolation test suite or isolated database fixture.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-20.04 - Error handling

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: testing | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/package.json:5; frontend/eslint.config.mjs:1
- Backend: test_llm.py:10; app/main.py:10; app/schemas/order.py:14
- Database: migrations/env.py:71
- Gap / impact: Rollback/error handling exists; post-commit errors and diagnostics need work.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-20.05 - UI completeness

**PARTIAL / STATIC_REVIEW** | Origin: PHASE1 | Module: testing | Risk: MEDIUM | Action: IMPROVE

- Frontend: frontend/package.json:5; frontend/eslint.config.mjs:1
- Backend: test_llm.py:10; app/main.py:10; app/schemas/order.py:14
- Database: migrations/env.py:71
- Gap / impact: Core screens exist; scanner, role bootstrap, currency and accessibility incomplete.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07

### PH1-20.06 - End-to-end workflow testing

**NOT_FOUND / STATIC_REVIEW** | Origin: PHASE1 | Module: testing | Risk: HIGH | Action: BUILD

- Frontend: NOT_FOUND; adjacent source inspected: frontend/package.json:5; frontend/eslint.config.mjs:1
- Backend: NOT_FOUND; adjacent source inspected: test_llm.py:10; app/main.py:10; app/schemas/order.py:14
- Database: NOT_FOUND; adjacent schema inspected: migrations/env.py:71
- Gap / impact: No business end-to-end tests; test_llm.py calls an external AI service.
- Dependencies: Permission enforcement and isolated acceptance tests; documents 06/07
