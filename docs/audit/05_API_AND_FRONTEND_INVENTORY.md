# API and frontend inventory

Audit: 2026-11-26. All entries are STATIC_REVIEW; no HTTP requests, login, browser rendering or production access occurred. API inventory was extracted from actual decorators and service calls without importing the application. Source paths are repository-relative. Short consumer paths below are relative to frontend/app/(app)/ when the full prefix is omitted.

## Backend inventory conventions

Authentication uses Supabase get_user plus active local profile and (except platform admins) active business (app/auth/dependencies.py:13). Business routes generally use get_current_user only: authentication is **not** granular permission enforcement. Platform business management uses require_platform_admin. No business route references require_permission. Tenant enforcement descriptions refer to inspected service predicates and parent scoping, not deployed RLS. No direct frontend Supabase database client was identified.

Declared response models appear below. Where absent, the actual service return is ORM serialization or a handcrafted dictionary, not a formal response contract. Associated models are models referenced by the selected service function; helper functions may touch additional entities. Model and schema appendices complete the cross-reference.


### GET /businesses

- Purpose: get businesses.
- Route evidence: app/routes/businesses.py:16.
- Authentication: Platform administrator. Permission: Platform admin flag.
- Tenant enforcement: Explicit cross-tenant platform-admin capability; admin-only guard.
- Request parameters/schema: current_user=Depends(require_platform_admin).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/business_service.py:67 (get_businesses).
- Related models: Business.
- Frontend consumer module(s): frontend/app/(app)/admin/businesses/page.tsx:46; settings/_lib/settings-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: Admin guard exists; creation does not provision default roles/owner.

### POST /businesses

- Purpose: create business.
- Route evidence: app/routes/businesses.py:21.
- Authentication: Platform administrator. Permission: Platform admin flag.
- Tenant enforcement: Explicit cross-tenant platform-admin capability; admin-only guard.
- Request parameters/schema: business: BusinessCreate, current_user=Depends(require_platform_admin).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/business_service.py:26 (create_business).
- Related models: Business.
- Frontend consumer module(s): frontend/app/(app)/admin/businesses/page.tsx:46; settings/_lib/settings-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: Admin guard exists; creation does not provision default roles/owner.

### GET /businesses/{business_id}

- Purpose: get business.
- Route evidence: app/routes/businesses.py:29.
- Authentication: Platform administrator. Permission: Platform admin flag.
- Tenant enforcement: Explicit cross-tenant platform-admin capability; admin-only guard.
- Request parameters/schema: business_id: UUID, current_user=Depends(require_platform_admin).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/business_service.py:83 (get_business).
- Related models: Business.
- Frontend consumer module(s): frontend/app/(app)/admin/businesses/page.tsx:46; settings/_lib/settings-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: Admin guard exists; creation does not provision default roles/owner.

### PATCH /businesses/{business_id}/status

- Purpose: update business status.
- Route evidence: app/routes/businesses.py:37.
- Authentication: Platform administrator. Permission: Platform admin flag.
- Tenant enforcement: Explicit cross-tenant platform-admin capability; admin-only guard.
- Request parameters/schema: business_id: UUID, status_update: BusinessStatusUpdate, current_user=Depends(require_platform_admin).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/business_service.py:101 (update_business_status).
- Related models: Business.
- Frontend consumer module(s): frontend/app/(app)/admin/businesses/page.tsx:46; settings/_lib/settings-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: Admin guard exists; creation does not provision default roles/owner.

### GET /businesses/{business_id}/users

- Purpose: get business users.
- Route evidence: app/routes/businesses.py:49.
- Authentication: Platform administrator. Permission: Platform admin flag.
- Tenant enforcement: Explicit cross-tenant platform-admin capability; admin-only guard.
- Request parameters/schema: business_id: UUID, current_user=Depends(require_platform_admin).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/business_service.py:132 (get_business_users).
- Related models: Business, Profile, Role.
- Frontend consumer module(s): frontend/app/(app)/admin/businesses/page.tsx:46; settings/_lib/settings-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: Admin guard exists; creation does not provision default roles/owner.

### GET /business/settings

- Purpose: get business settings.
- Route evidence: app/routes/businesses.py:57.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: BusinessSettingsResponse.
- Service: app/services/business_service.py:173 (get_business_settings).
- Related models: Business.
- Frontend consumer module(s): frontend/app/(app)/admin/businesses/page.tsx:46; settings/_lib/settings-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### PATCH /business/settings

- Purpose: update business settings.
- Route evidence: app/routes/businesses.py:65.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: settings: BusinessSettingsUpdate, current_user=Depends(get_current_user).
- Response: BusinessSettingsResponse.
- Service: app/services/business_service.py:191 (update_business_settings).
- Related models: Business.
- Frontend consumer module(s): frontend/app/(app)/admin/businesses/page.tsx:46; settings/_lib/settings-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /categories

- Purpose: create category.
- Route evidence: app/routes/categories.py:12.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: category: CategoryCreate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/category_service.py:8 (create_category).
- Related models: Category.
- Frontend consumer module(s): frontend/app/(app)/products/_lib/product-api.ts:76.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /categories

- Purpose: get categories.
- Route evidence: app/routes/categories.py:22.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/category_service.py:34 (get_categories_for_business).
- Related models: Category.
- Frontend consumer module(s): frontend/app/(app)/products/_lib/product-api.ts:76.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### PATCH /categories/{category_id}

- Purpose: update category.
- Route evidence: app/routes/categories.py:29.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: category_id: UUID, category: CategoryUpdate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/category_service.py:50 (update_category).
- Related models: Category.
- Frontend consumer module(s): frontend/app/(app)/products/_lib/product-api.ts:76.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### PATCH /categories/{category_id}/archive

- Purpose: archive category.
- Route evidence: app/routes/categories.py:42.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: category_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/category_service.py:88 (archive_category).
- Related models: Category.
- Frontend consumer module(s): frontend/app/(app)/products/_lib/product-api.ts:76.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /customers

- Purpose: create customer.
- Route evidence: app/routes/customers.py:13.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: customer: CustomerCreate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/customer_service.py:18 (create_customer).
- Related models: Customer.
- Frontend consumer module(s): frontend/app/(app)/customers/_lib/customer-api.ts; pos/_lib/pos-api.ts; orders/_lib/order-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /customers

- Purpose: get customers.
- Route evidence: app/routes/customers.py:24.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: search: str | None=Query(default=None), current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/customer_service.py:50 (get_customers_for_business).
- Related models: Customer.
- Frontend consumer module(s): frontend/app/(app)/customers/_lib/customer-api.ts; pos/_lib/pos-api.ts; orders/_lib/order-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /customers/{customer_id}

- Purpose: get customer.
- Route evidence: app/routes/customers.py:35.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: customer_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/customer_service.py:72 (get_customer).
- Related models: Customer.
- Frontend consumer module(s): frontend/app/(app)/customers/_lib/customer-api.ts; pos/_lib/pos-api.ts; orders/_lib/order-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /customers/{customer_id}/profile

- Purpose: get customer profile.
- Route evidence: app/routes/customers.py:46.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: customer_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: customer, summary, orders, returns.
- Service: app/services/customer_service.py:97 (get_customer_profile).
- Related models: Customer, Invoice, Order, Payment, Refund.
- Frontend consumer module(s): frontend/app/(app)/customers/_lib/customer-api.ts; pos/_lib/pos-api.ts; orders/_lib/order-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### PATCH /customers/{customer_id}

- Purpose: update customer.
- Route evidence: app/routes/customers.py:57.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: customer_id: UUID, customer: CustomerUpdate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/customer_service.py:250 (update_customer).
- Related models: Customer.
- Frontend consumer module(s): frontend/app/(app)/customers/_lib/customer-api.ts; pos/_lib/pos-api.ts; orders/_lib/order-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### PATCH /customers/{customer_id}/archive

- Purpose: archive customer.
- Route evidence: app/routes/customers.py:70.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: customer_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/customer_service.py:291 (archive_customer).
- Related models: Customer.
- Frontend consumer module(s): frontend/app/(app)/customers/_lib/customer-api.ts; pos/_lib/pos-api.ts; orders/_lib/order-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /inventory/opening-stock

- Purpose: create opening stock.
- Route evidence: app/routes/inventory.py:21.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: stock: OpeningStockCreate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/inventory_service.py:13 (create_opening_stock).
- Related models: InventoryMovement, Product.
- Frontend consumer module(s): frontend/app/(app)/inventory/_lib/inventory-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /inventory/receive

- Purpose: receive stock.
- Route evidence: app/routes/inventory.py:32.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: stock: StockReceiveCreate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/inventory_service.py:66 (receive_stock).
- Related models: InventoryMovement, Product.
- Frontend consumer module(s): frontend/app/(app)/inventory/_lib/inventory-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: Overlaps receipts; no supplier/cost/date document association.

### POST /inventory/receipts

- Purpose: create stock receipt.
- Route evidence: app/routes/inventory.py:43.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: receipt: StockReceiptCreate, current_user=Depends(get_current_user).
- Response: StockReceiptDetail.
- Service: app/services/stock_receipt_service.py:37 (create_stock_receipt).
- Related models: InventoryMovement, Product, StockReceipt, StockReceiptItem, Supplier.
- Frontend consumer module(s): frontend/app/(app)/inventory/_lib/inventory-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /inventory/receipts

- Purpose: get stock receipts.
- Route evidence: app/routes/inventory.py:54.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: list[StockReceiptListItem].
- Service: app/services/stock_receipt_service.py:171 (get_stock_receipts).
- Related models: StockReceipt, Supplier.
- Frontend consumer module(s): frontend/app/(app)/inventory/_lib/inventory-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /inventory/receipts/{receipt_id}

- Purpose: get stock receipt.
- Route evidence: app/routes/inventory.py:59.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: receipt_id: UUID, current_user=Depends(get_current_user).
- Response: StockReceiptDetail.
- Service: app/services/stock_receipt_service.py:210 (get_stock_receipt).
- Related models: Product, Profile, StockReceipt, StockReceiptItem, Supplier.
- Frontend consumer module(s): frontend/app/(app)/inventory/_lib/inventory-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /inventory/low-stock

- Purpose: get low stock products.
- Route evidence: app/routes/inventory.py:73.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/inventory_service.py:156 (get_low_stock_products).
- Related models: InventoryMovement, Product.
- Frontend consumer module(s): frontend/app/(app)/inventory/_lib/inventory-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /inventory/products/{product_id}/stock

- Purpose: get product stock.
- Route evidence: app/routes/inventory.py:78.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: product_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: product_id, current_stock.
- Service: app/services/inventory_service.py:119 (get_product_stock).
- Related models: InventoryMovement, Product.
- Frontend consumer module(s): frontend/app/(app)/inventory/_lib/inventory-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /inventory/products/{product_id}/movements

- Purpose: get product movements.
- Route evidence: app/routes/inventory.py:89.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: product_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/inventory_service.py:282 (get_product_movements).
- Related models: InventoryMovement, Product.
- Frontend consumer module(s): frontend/app/(app)/inventory/_lib/inventory-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /inventory/adjust

- Purpose: adjust stock.
- Route evidence: app/routes/inventory.py:100.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: adjustment: StockAdjustmentCreate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/inventory_service.py:209 (adjust_stock).
- Related models: InventoryMovement, Product.
- Frontend consumer module(s): frontend/app/(app)/inventory/_lib/inventory-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: S03: negative stock check not serialized with concurrent decrements.

### GET /invoices

- Purpose: get invoices.
- Route evidence: app/routes/invoices.py:13.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: search: str | None=Query(default=None), start_date: date | None=Query(default=None), end_date: date | None=Query(default=None), current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/invoice_service.py:42 (get_invoices).
- Related models: Customer, Invoice, Order, Payment.
- Frontend consumer module(s): frontend/app/(app)/invoices/page.tsx:61; frontend/app/(app)/invoices/[invoice_id]/page.tsx:115.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /invoices/{invoice_id}

- Purpose: get invoice.
- Route evidence: app/routes/invoices.py:28.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: invoice_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: invoice, business, customer, items, totals, payment.
- Service: app/services/invoice_service.py:133 (get_invoice).
- Related models: Business, Customer, Invoice, Order, OrderItem, Payment, Product.
- Frontend consumer module(s): frontend/app/(app)/invoices/page.tsx:61; frontend/app/(app)/invoices/[invoice_id]/page.tsx:115.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /invoices/{invoice_id}/pdf

- Purpose: get invoice pdf.
- Route evidence: app/routes/invoices.py:39.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: invoice_id: UUID, current_user=Depends(get_current_user).
- Response: application/pdf bytes with attachment filename.
- Service: app/services/invoice_service.py:299 (generate_invoice_pdf).
- Related models: Business, Customer, Invoice, Payment.
- Frontend consumer module(s): frontend/app/(app)/invoices/page.tsx:61; frontend/app/(app)/invoices/[invoice_id]/page.tsx:115.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /checkout

- Purpose: checkout.
- Route evidence: app/routes/orders.py:13.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: checkout_data: CheckoutRequest, current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: message, order_id, invoice_id, invoice_number, subtotal, discount_amount, tax_amount, total_amount, payment, items.
- Service: app/services/order_service.py:198 (checkout).
- Related models: Customer, InventoryMovement, Invoice, Order, OrderItem, Payment, Product.
- Frontend consumer module(s): frontend/app/(app)/pos/_lib/pos-api.ts; orders/_lib/order-api.ts; returns/_lib/return-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: S02/S03/S04/S06: permissions, shared locking protocol, retry idempotency, quantity precision.

### GET /orders

- Purpose: get orders.
- Route evidence: app/routes/orders.py:24.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/order_service.py:108 (get_orders).
- Related models: Invoice, Order.
- Frontend consumer module(s): frontend/app/(app)/pos/_lib/pos-api.ts; orders/_lib/order-api.ts; returns/_lib/return-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /orders/{order_id}

- Purpose: get order.
- Route evidence: app/routes/orders.py:29.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: order_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/order_service.py:149 (get_order).
- Related models: Invoice, Order, OrderItem, Payment.
- Frontend consumer module(s): frontend/app/(app)/pos/_lib/pos-api.ts; orders/_lib/order-api.ts; returns/_lib/return-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /products

- Purpose: get products.
- Route evidence: app/routes/products.py:14.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: search: Optional[str]=Query(default=None), category_id: Optional[UUID]=Query(default=None), status: Optional[str]=Query(default=None), current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/product_service.py:12 (get_products_for_business).
- Related models: Product.
- Frontend consumer module(s): frontend/app/(app)/products/_lib/product-api.ts:103; pos/_lib/pos-api.ts; inventory/_lib/inventory-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /products

- Purpose: create product.
- Route evidence: app/routes/products.py:29.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: product: ProductCreate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/product_service.py:44 (create_product).
- Related models: Category, Product.
- Frontend consumer module(s): frontend/app/(app)/products/_lib/product-api.ts:103; pos/_lib/pos-api.ts; inventory/_lib/inventory-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### PATCH /products/{product_id}

- Purpose: update product.
- Route evidence: app/routes/products.py:40.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: product_id: UUID, product: ProductUpdate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/product_service.py:93 (update_product).
- Related models: Category, Product.
- Frontend consumer module(s): frontend/app/(app)/products/_lib/product-api.ts:103; pos/_lib/pos-api.ts; inventory/_lib/inventory-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### PATCH /products/{product_id}/archive

- Purpose: archive product.
- Route evidence: app/routes/products.py:53.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: product_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/product_service.py:150 (archive_product).
- Related models: Product.
- Frontend consumer module(s): frontend/app/(app)/products/_lib/product-api.ts:103; pos/_lib/pos-api.ts; inventory/_lib/inventory-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /products/{product_id}/suppliers/{supplier_id}

- Purpose: assign supplier to product.
- Route evidence: app/routes/products.py:64.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: product_id: UUID, supplier_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/product_service.py:188 (assign_supplier_to_product).
- Related models: Product, ProductSupplier, Supplier.
- Frontend consumer module(s): NOT_FOUND.
- Completeness: BACKEND_ONLY.
- Issues: Tenant-checked association API has no product-supplier UI.

### GET /products/{product_id}/suppliers

- Purpose: get product suppliers.
- Route evidence: app/routes/products.py:77.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: product_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/product_service.py:259 (get_suppliers_for_product).
- Related models: Product, ProductSupplier, Supplier.
- Frontend consumer module(s): NOT_FOUND.
- Completeness: BACKEND_ONLY.
- Issues: Tenant-checked association API has no product-supplier UI.

### GET /reports/dashboard

- Purpose: get dashboard report.
- Route evidence: app/routes/reports.py:13.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: range: ReportRange=Query(default=ReportRange.today), start_date: date | None=Query(default=None), end_date: date | None=Query(default=None), current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: total_sales, order_count, total_refunds, net_sales, products_sold, average_order_value, low_stock_count.
- Service: app/services/report_service.py:140 (get_dashboard).
- Related models: Order, OrderItem, Refund.
- Frontend consumer module(s): frontend/app/(app)/reports/_lib/report-api.ts:49; frontend/app/(app)/dashboard/page.tsx:39.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /reports/sales

- Purpose: get sales report.
- Route evidence: app/routes/reports.py:28.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: range: ReportRange=Query(default=ReportRange.today), start_date: date | None=Query(default=None), end_date: date | None=Query(default=None), current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: sales_over_time, payment_methods, order_totals.
- Service: app/services/report_service.py:208 (get_sales_report).
- Related models: Order, Payment.
- Frontend consumer module(s): frontend/app/(app)/reports/_lib/report-api.ts:49; frontend/app/(app)/dashboard/page.tsx:39.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /reports/products

- Purpose: get products report.
- Route evidence: app/routes/reports.py:43.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: range: ReportRange=Query(default=ReportRange.today), start_date: date | None=Query(default=None), end_date: date | None=Query(default=None), current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: top_by_quantity, top_by_revenue, low_stock_products.
- Service: app/services/report_service.py:306 (get_products_report).
- Related models: Order, OrderItem, Product.
- Frontend consumer module(s): frontend/app/(app)/reports/_lib/report-api.ts:49; frontend/app/(app)/dashboard/page.tsx:39.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /reports/customers

- Purpose: get customers report.
- Route evidence: app/routes/reports.py:58.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: range: ReportRange=Query(default=ReportRange.today), start_date: date | None=Query(default=None), end_date: date | None=Query(default=None), current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: top_customers_by_spend, customer_order_counts.
- Service: app/services/report_service.py:400 (get_customers_report).
- Related models: Customer, Order.
- Frontend consumer module(s): frontend/app/(app)/reports/_lib/report-api.ts:49; frontend/app/(app)/dashboard/page.tsx:39.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /reports/returns

- Purpose: get returns report.
- Route evidence: app/routes/reports.py:73.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: range: ReportRange=Query(default=ReportRange.today), start_date: date | None=Query(default=None), end_date: date | None=Query(default=None), current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: refund_total, return_count, daily.
- Service: app/services/report_service.py:470 (get_returns_report).
- Related models: Refund.
- Frontend consumer module(s): frontend/app/(app)/reports/_lib/report-api.ts:49; frontend/app/(app)/dashboard/page.tsx:39.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /reports/inventory

- Purpose: get inventory report.
- Route evidence: app/routes/reports.py:88.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: No declared response_model; dict keys: current_inventory, movement_history, inventory_value.
- Service: app/services/report_service.py:541 (get_inventory_report).
- Related models: InventoryMovement, Product.
- Frontend consumer module(s): frontend/app/(app)/reports/_lib/report-api.ts:49; frontend/app/(app)/dashboard/page.tsx:39.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /returns

- Purpose: create return.
- Route evidence: app/routes/returns.py:13.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: return_data: ReturnRequest, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/return_service.py:273 (create_return).
- Related models: InventoryMovement, Order, OrderItem, Refund, ReturnItem.
- Frontend consumer module(s): frontend/app/(app)/returns/_lib/return-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /returns

- Purpose: get returns.
- Route evidence: app/routes/returns.py:24.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/return_service.py:108 (get_returns).
- Related models: Refund.
- Frontend consumer module(s): frontend/app/(app)/returns/_lib/return-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /returns/{return_id}

- Purpose: get return.
- Route evidence: app/routes/returns.py:29.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: return_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/return_service.py:152 (get_return).
- Related models: Invoice, Order, Refund, ReturnItem.
- Frontend consumer module(s): frontend/app/(app)/returns/_lib/return-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /roles

- Purpose: create role.
- Route evidence: app/routes/roles.py:11.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: role: RoleCreate, current_user: Profile=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/role_service.py:8 (create_role).
- Related models: Role.
- Frontend consumer module(s): NOT_FOUND.
- Completeness: BACKEND_ONLY.
- Issues: Role creation has no seed/permission assignment. Required RoleCreate.business_id ignored in favor of current tenant.

### GET /my-roles

- Purpose: get my roles.
- Route evidence: app/routes/roles.py:19.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile tenant; create-user platform admin may select target business with same-business role check.
- Request parameters/schema: current_user: Profile=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/role_service.py:35 (get_roles_for_business).
- Related models: Role.
- Frontend consumer module(s): frontend/app/(app)/settings/users/page.tsx:94.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### GET /suppliers

- Purpose: get suppliers.
- Route evidence: app/routes/suppliers.py:13.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/supplier_service.py:8 (get_suppliers_for_business).
- Related models: Supplier.
- Frontend consumer module(s): frontend/app/(app)/suppliers/_lib/supplier-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /suppliers

- Purpose: create supplier.
- Route evidence: app/routes/suppliers.py:20.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: supplier: SupplierCreate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/supplier_service.py:22 (create_supplier).
- Related models: Supplier.
- Frontend consumer module(s): frontend/app/(app)/suppliers/_lib/supplier-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### PATCH /suppliers/{supplier_id}

- Purpose: update supplier.
- Route evidence: app/routes/suppliers.py:31.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: supplier_id: UUID, supplier: SupplierUpdate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/supplier_service.py:54 (update_supplier).
- Related models: Supplier.
- Frontend consumer module(s): frontend/app/(app)/suppliers/_lib/supplier-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### PATCH /suppliers/{supplier_id}/archive

- Purpose: archive supplier.
- Route evidence: app/routes/suppliers.py:44.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile business_id filters / validated parent ownership in service.
- Request parameters/schema: supplier_id: UUID, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/supplier_service.py:95 (archive_supplier).
- Related models: Supplier.
- Frontend consumer module(s): frontend/app/(app)/suppliers/_lib/supplier-api.ts; inventory/receipts/_lib/stock-receipt-api.ts.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /users

- Purpose: create user.
- Route evidence: app/routes/users.py:16.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile tenant; create-user platform admin may select target business with same-business role check.
- Request parameters/schema: user: UserCreate, current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/user_service.py:27 (create_user).
- Related models: Business, Profile, Role.
- Frontend consumer module(s): frontend/app/login/page.tsx:32; frontend/app/(app)/layout.tsx:27; frontend/app/(app)/settings/users/page.tsx:92; frontend/components/ui/app-header.tsx:20.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: S02/S10: any authenticated user may create tenant users with existing roles; Supabase and SQL DB provisioning not atomic.

### GET /users

- Purpose: get users.
- Route evidence: app/routes/users.py:24.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile tenant; create-user platform admin may select target business with same-business role check.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/user_service.py:105 (get_users).
- Related models: Profile, Role.
- Frontend consumer module(s): frontend/app/login/page.tsx:32; frontend/app/(app)/layout.tsx:27; frontend/app/(app)/settings/users/page.tsx:92; frontend/components/ui/app-header.tsx:20.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /login

- Purpose: login.
- Route evidence: app/routes/users.py:28.
- Authentication: Public. Permission: Not applicable.
- Tenant enforcement: No tenant data selection in this route; login identity delegated to Supabase.
- Request parameters/schema: user: UserLogin, response: Response.
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/user_service.py:129 (login_user).
- Related models: See auth/session or helper model references.
- Frontend consumer module(s): frontend/app/login/page.tsx:32; frontend/app/(app)/layout.tsx:27; frontend/app/(app)/settings/users/page.tsx:92; frontend/components/ui/app-header.tsx:20.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: S07: no refresh endpoint, no app rate limit/lockout configuration; Supabase runtime policy unverified.

### GET /me

- Purpose: get me.
- Route evidence: app/routes/users.py:54.
- Authentication: Active authenticated profile/business. Permission: NONE: no operation permission dependency.
- Tenant enforcement: Current profile tenant; create-user platform admin may select target business with same-business role check.
- Request parameters/schema: current_user=Depends(get_current_user).
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: app/services/user_service.py:23 (current_user_response).
- Related models: See auth/session or helper model references.
- Frontend consumer module(s): frontend/app/login/page.tsx:32; frontend/app/(app)/layout.tsx:27; frontend/app/(app)/settings/users/page.tsx:92; frontend/components/ui/app-header.tsx:20.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

### POST /logout

- Purpose: logout.
- Route evidence: app/routes/users.py:58.
- Authentication: Public. Permission: Not applicable.
- Tenant enforcement: No tenant data selection in this route; login identity delegated to Supabase.
- Request parameters/schema: response: Response.
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: Inline handler; see route evidence.
- Related models: See auth/session or helper model references.
- Frontend consumer module(s): frontend/app/login/page.tsx:32; frontend/app/(app)/layout.tsx:27; frontend/app/(app)/settings/users/page.tsx:92; frontend/components/ui/app-header.tsx:20.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: S01/S07: cookie removal only, no server revocation or QueryClient clear.

### GET /

- Purpose: home.
- Route evidence: app/main.py:33.
- Authentication: Public. Permission: Not applicable.
- Tenant enforcement: No tenant data selection in this route; login identity delegated to Supabase.
- Request parameters/schema: .
- Response: No declared response_model; ORM/list/dict from service; see source.
- Service: Inline handler; see route evidence.
- Related models: See auth/session or helper model references.
- Frontend consumer module(s): No frontend consumer; API liveness only.
- Completeness: IMPLEMENTED (narrow source endpoint); cross-cutting S01-S08 apply.
- Issues: No operation-level authorization; response contracts/pagination often absent.

Total explicit application endpoints: **59**. FastAPI also defaults to /openapi.json, /docs and /redoc (app/main.py:10); these are framework routes, not business handlers. README.md:21 advertises /health but source defines only GET / for liveness.

## Request/response schema inventory

All Pydantic and enum classes are listed with exact field/validator definitions. User/password fields shown are schema names only, not values. Model definitions are in document 04. This source-only inventory is not an executed OpenAPI contract.

### app/schemas/business.py

**BusinessCreate** (app/schemas/business.py:8)

```python
class BusinessCreate(BaseModel):
    name: str = Field(min_length=1)

    @field_validator('name')
    @classmethod
    def trim_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError('Business name is required')
        return value
```

**BusinessSettingsResponse** (app/schemas/business.py:22)

```python
class BusinessSettingsResponse(BaseModel):
    id: str
    name: str
    logo_url: str | None
    address: str | None
    phone: str | None
    email: str | None
    currency: str
    default_tax_rate: Decimal
    tax_label: str
    invoice_prefix: str
    invoice_business_name: str | None
    invoice_business_details: str | None
```

**BusinessSettingsUpdate** (app/schemas/business.py:37)

```python
class BusinessSettingsUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    logo_url: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=50)
    email: EmailStr | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    default_tax_rate: Decimal | None = Field(default=None, ge=0, le=100)
    tax_label: str | None = Field(default=None, min_length=1, max_length=50)
    invoice_prefix: str | None = Field(default=None, min_length=1, max_length=20)
    invoice_business_name: str | None = Field(default=None, max_length=255)
    invoice_business_details: str | None = None

    @field_validator('logo_url', 'address', 'phone', 'invoice_business_name', 'invoice_business_details', mode='before')
    @classmethod
    def trim_optional_string(cls, value):
        if value is None:
            return None
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator('name', 'tax_label', mode='before')
    @classmethod
    def trim_required_string(cls, value):
        if value is None:
            return None
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError('Value cannot be blank')
            return value
        return value

    @field_validator('currency', mode='before')
    @classmethod
    def validate_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip().upper()
        if not re.fullmatch('[A-Z]{3}', value):
            raise ValueError('Currency must be a 3-letter uppercase code')
        return value

    @field_validator('invoice_prefix', mode='before')
    @classmethod
    def validate_invoice_prefix(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip().upper().rstrip('-')
        if not value:
            raise ValueError('Invoice prefix is required')
        if len(value) > 20:
            raise ValueError('Invoice prefix is too long')
        if not re.fullmatch('[A-Z0-9]+', value):
            raise ValueError('Invoice prefix may contain only letters and numbers')
        return value
```

**BusinessStatusUpdate** (app/schemas/business.py:120)

```python
class BusinessStatusUpdate(BaseModel):
    status: Literal['active', 'inactive', 'archived']
```


### app/schemas/category.py

**CategoryCreate** (app/schemas/category.py:4)

```python
class CategoryCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1)

    @field_validator('name')
    @classmethod
    def trim_name(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError('Category name is required')
        return value
```

**CategoryUpdate** (app/schemas/category.py:20)

```python
class CategoryUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1)

    @field_validator('name')
    @classmethod
    def trim_name(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError('Category name is required')
        return value
```


### app/schemas/customer.py

**CustomerBase** (app/schemas/customer.py:9)

```python
class CustomerBase(BaseModel):
    model_config = ConfigDict(extra='forbid')

    @field_validator('name', 'phone', 'email', 'address', 'notes', mode='before', check_fields=False)
    @classmethod
    def trim_optional_text(cls, value):
        if value is None:
            return None
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value
```

**CustomerCreate** (app/schemas/customer.py:25)

```python
class CustomerCreate(CustomerBase):
    name: str = Field(min_length=1)
    phone: str | None = None
    email: EmailStr | None = None
    address: str | None = None
    customer_type: CustomerType = 'individual'
    notes: str | None = Field(default=None, max_length=2000)
```

**CustomerUpdate** (app/schemas/customer.py:34)

```python
class CustomerUpdate(CustomerBase):
    name: str | None = Field(default=None, min_length=1)
    phone: str | None = None
    email: EmailStr | None = None
    address: str | None = None
    customer_type: CustomerType | None = None
    notes: str | None = Field(default=None, max_length=2000)
    status: str | None = None
```


### app/schemas/inventory.py

**OpeningStockCreate** (app/schemas/inventory.py:8)

```python
class OpeningStockCreate(BaseModel):
    product_id: UUID
    quantity: Decimal = Field(gt=0)
    reference: str | None = None
    notes: str | None = None
```

**StockReceiveCreate** (app/schemas/inventory.py:15)

```python
class StockReceiveCreate(BaseModel):
    product_id: UUID
    quantity: Decimal = Field(gt=0)
    reference: str | None = None
    notes: str | None = None
```

**StockAdjustmentCreate** (app/schemas/inventory.py:22)

```python
class StockAdjustmentCreate(BaseModel):
    product_id: UUID
    adjustment_type: Literal['adjustment_in', 'adjustment_out', 'damaged', 'lost']
    quantity: Decimal = Field(gt=0)
    reference: str | None = None
    notes: str | None = None

    @field_validator('reference', 'notes')
    @classmethod
    def trim_optional_text(cls, value: str | None):
        if value is None:
            return None
        value = value.strip()
        return value or None

    @model_validator(mode='after')
    def require_reason_for_loss_events(self):
        if self.adjustment_type in {'damaged', 'lost'} and (not self.notes):
            raise ValueError('Notes are required for damaged or lost stock')
        return self
```


### app/schemas/order.py

**PaymentMethod** (app/schemas/order.py:8)

```python
class PaymentMethod(str, Enum):
    cash = 'cash'
    card = 'card'
    other = 'other'
```

**CheckoutItem** (app/schemas/order.py:14)

```python
class CheckoutItem(BaseModel):
    product_id: UUID
    quantity: Decimal = Field(gt=0)
```

**CheckoutRequest** (app/schemas/order.py:19)

```python
class CheckoutRequest(BaseModel):
    customer_id: UUID | None = None
    items: list[CheckoutItem] = Field(min_length=1)
    discount_amount: Decimal = Field(default=Decimal('0.00'), ge=0)
    payment_method: PaymentMethod
    payment_reference: str | None = None
```


### app/schemas/product.py

**ProductCreate** (app/schemas/product.py:8)

```python
class ProductCreate(BaseModel):
    category_id: UUID
    name: str = Field(min_length=1)
    sku: str = Field(min_length=1)
    barcode: str = Field(min_length=1)
    cost_price: Decimal = Field(ge=0)
    selling_price: Decimal = Field(ge=0)
    tax_rate: Decimal = Field(ge=0)
    low_stock_threshold: int = Field(default=0, ge=0)
```

**ProductUpdate** (app/schemas/product.py:19)

```python
class ProductUpdate(BaseModel):
    category_id: Optional[UUID] = None
    name: Optional[str] = Field(default=None, min_length=1)
    sku: Optional[str] = Field(default=None, min_length=1)
    barcode: Optional[str] = Field(default=None, min_length=1)
    cost_price: Optional[Decimal] = Field(default=None, ge=0)
    selling_price: Optional[Decimal] = Field(default=None, ge=0)
    tax_rate: Optional[Decimal] = Field(default=None, ge=0)
    status: Optional[str] = None
    low_stock_threshold: Optional[int] = Field(default=None, ge=0)
```


### app/schemas/report.py

**ReportRange** (app/schemas/report.py:4)

```python
class ReportRange(str, Enum):
    today = 'today'
    yesterday = 'yesterday'
    last_7_days = 'last_7_days'
    this_week = 'this_week'
    this_month = 'this_month'
    this_year = 'this_year'
    custom = 'custom'
```


### app/schemas/return_schema.py

**RefundMethod** (app/schemas/return_schema.py:8)

```python
class RefundMethod(str, Enum):
    cash = 'cash'
    card = 'card'
    other = 'other'
```

**ReturnItemRequest** (app/schemas/return_schema.py:14)

```python
class ReturnItemRequest(BaseModel):
    order_item_id: UUID
    quantity: Decimal = Field(gt=0)
```

**ReturnRequest** (app/schemas/return_schema.py:19)

```python
class ReturnRequest(BaseModel):
    order_id: UUID
    reason: str = Field(min_length=1)
    restock: bool
    items: list[ReturnItemRequest] = Field(min_length=1)
    refund_method: RefundMethod
    refund_reference: str | None = None
```


### app/schemas/role.py

**RoleCreate** (app/schemas/role.py:5)

```python
class RoleCreate(BaseModel):
    name: str = Field(min_length=1)
    business_id: UUID
```


### app/schemas/stock_receipt.py

**StockReceiptItemCreate** (app/schemas/stock_receipt.py:8)

```python
class StockReceiptItemCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    product_id: UUID
    quantity: Decimal = Field(gt=0)
    unit_cost: Decimal = Field(ge=0)
```

**StockReceiptCreate** (app/schemas/stock_receipt.py:16)

```python
class StockReceiptCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    supplier_id: UUID
    receipt_date: date
    reference: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)
    items: list[StockReceiptItemCreate] = Field(min_length=1)

    @field_validator('reference', 'notes')
    @classmethod
    def trim_optional_text(cls, value: str | None):
        if value is None:
            return None
        value = value.strip()
        return value or None

    @model_validator(mode='after')
    def reject_duplicate_products(self):
        product_ids = [item.product_id for item in self.items]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError('Duplicate product lines are not allowed')
        return self
```

**StockReceiptListItem** (app/schemas/stock_receipt.py:44)

```python
class StockReceiptListItem(BaseModel):
    id: UUID
    supplier_id: UUID
    supplier_name: str
    receipt_date: date
    reference: str | None
    total_cost: Decimal
    status: str
    created_at: datetime
```

**StockReceiptDetailSupplier** (app/schemas/stock_receipt.py:55)

```python
class StockReceiptDetailSupplier(BaseModel):
    id: UUID
    name: str
    contact_person: str | None = None
    phone: str | None = None
    email: str | None = None
```

**StockReceiptDetailItem** (app/schemas/stock_receipt.py:63)

```python
class StockReceiptDetailItem(BaseModel):
    id: UUID
    product_id: UUID
    product_name: str
    product_sku: str
    quantity: Decimal
    unit_cost: Decimal
    line_total: Decimal
```

**StockReceiptDetail** (app/schemas/stock_receipt.py:73)

```python
class StockReceiptDetail(BaseModel):
    id: UUID
    supplier: StockReceiptDetailSupplier
    receipt_date: date
    reference: str | None
    notes: str | None
    total_cost: Decimal
    status: str
    created_by: UUID
    created_by_name: str | None = None
    created_at: datetime
    updated_at: datetime
    items: list[StockReceiptDetailItem]
```


### app/schemas/supplier.py

**SupplierBase** (app/schemas/supplier.py:6)

```python
class SupplierBase(BaseModel):
    model_config = ConfigDict(extra='forbid')

    @field_validator('name', 'contact_person', 'phone', 'email', 'address', 'notes', mode='before', check_fields=False)
    @classmethod
    def trim_text(cls, value):
        if value is None:
            return None
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value
```

**SupplierCreate** (app/schemas/supplier.py:31)

```python
class SupplierCreate(SupplierBase):
    name: str = Field(min_length=1)
    contact_person: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    email: str = Field(min_length=1)
    address: str = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=2000)
```

**SupplierUpdate** (app/schemas/supplier.py:40)

```python
class SupplierUpdate(SupplierBase):
    name: Optional[str] = Field(default=None, min_length=1)
    contact_person: Optional[str] = Field(default=None, min_length=1)
    phone: Optional[str] = Field(default=None, min_length=1)
    email: Optional[str] = Field(default=None, min_length=1)
    address: Optional[str] = Field(default=None, min_length=1)
    notes: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[str] = None
```


### app/schemas/user.py

**UserCreate** (app/schemas/user.py:6)

```python
class UserCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1)
    email: EmailStr
    password: str = Field(min_length=6)
    business_id: UUID | None = None
    role_id: UUID

    @field_validator('name')
    @classmethod
    def trim_name(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError('Name is required')
        return value
```

**UserLogin** (app/schemas/user.py:25)

```python
class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)
```


## Frontend route and screen inventory

All filesystem page.tsx routes follow. Only (app) layout checks /me; UI operation gates are absent. The sidebar hides platform administration for non-admins, while its API independently checks admin. Public root/login have no business screen guard. Responsive and accessibility observations are from source, not rendered validation. Evidence snippets list all matched form labels, table headers, search/action/status/accessibility/layout markers from the page and its local components; report-table columns can be dynamic.


### /admin/businesses - Platform business directory

Source: frontend/app/(app)/admin/businesses/page.tsx:1. Create name, view details/users, activate/deactivate; admin navigation conditional.

API dependencies: GET/POST /businesses; GET /businesses/{id}, /businesses/{id}/users; PATCH status.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/admin/businesses/page.tsx:76 | const [loading, setLoading] = useState(true) |
| frontend/app/(app)/admin/businesses/page.tsx:77 | const [detailLoading, setDetailLoading] = useState(false) |
| frontend/app/(app)/admin/businesses/page.tsx:93 | setLoading(true) |
| frontend/app/(app)/admin/businesses/page.tsx:110 | setLoading(false) |
| frontend/app/(app)/admin/businesses/page.tsx:123 | setDetailLoading(true) |
| frontend/app/(app)/admin/businesses/page.tsx:139 | setDetailLoading(false) |
| frontend/app/(app)/admin/businesses/page.tsx:218 | {error ? ( |
| frontend/app/(app)/admin/businesses/page.tsx:230 | <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_420px]"> |
| frontend/app/(app)/admin/businesses/page.tsx:237 | <form className="flex gap-2" onSubmit={createBusiness}> |
| frontend/app/(app)/admin/businesses/page.tsx:240 | placeholder="Business name" |
| frontend/app/(app)/admin/businesses/page.tsx:249 | <div className="overflow-x-auto rounded-lg border"> |
| frontend/app/(app)/admin/businesses/page.tsx:253 | <th className="px-4 py-3 font-medium">Name</th> |
| frontend/app/(app)/admin/businesses/page.tsx:254 | <th className="px-4 py-3 font-medium">Status</th> |
| frontend/app/(app)/admin/businesses/page.tsx:255 | <th className="px-4 py-3 font-medium">Created</th> |
| frontend/app/(app)/admin/businesses/page.tsx:256 | <th className="px-4 py-3 text-right font-medium">Actions</th> |
| frontend/app/(app)/admin/businesses/page.tsx:260 | {loading ? ( |
| frontend/app/(app)/admin/businesses/page.tsx:263 | Loading businesses... |
| frontend/app/(app)/admin/businesses/page.tsx:269 | No businesses have been created yet. |
| frontend/app/(app)/admin/businesses/page.tsx:290 | onClick={() => selectBusiness(business.id)} |
| frontend/app/(app)/admin/businesses/page.tsx:299 | onClick={() => |
| frontend/app/(app)/admin/businesses/page.tsx:320 | onClick={() => changeStatus(business, "archived")} |
| frontend/app/(app)/admin/businesses/page.tsx:341 | {detailLoading ? ( |
| frontend/app/(app)/admin/businesses/page.tsx:344 | Loading detail... |
| frontend/app/(app)/admin/businesses/page.tsx:361 | <th className="px-3 py-2 font-medium">User</th> |
| frontend/app/(app)/admin/businesses/page.tsx:362 | <th className="px-3 py-2 font-medium">Role</th> |
| frontend/app/(app)/admin/businesses/page.tsx:363 | <th className="px-3 py-2 font-medium">Status</th> |
| frontend/app/(app)/admin/businesses/page.tsx:370 | No users found. |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /customers/[customer_id] - Customer profile

Source: frontend/app/(app)/customers/[customer_id]/page.tsx:1. Read contact/type/notes, totals, purchase and return history; back link.

API dependencies: GET /customers/{customer_id}/profile; GET /business/settings.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/customers/[customer_id]/page.tsx:56 | const [loading, setLoading] = useState(true) |
| frontend/app/(app)/customers/[customer_id]/page.tsx:63 | setLoading(true) |
| frontend/app/(app)/customers/[customer_id]/page.tsx:88 | setLoading(false) |
| frontend/app/(app)/customers/[customer_id]/page.tsx:105 | href="/customers" |
| frontend/app/(app)/customers/[customer_id]/page.tsx:120 | {loading ? ( |
| frontend/app/(app)/customers/[customer_id]/page.tsx:123 | Loading customer profile... |
| frontend/app/(app)/customers/[customer_id]/page.tsx:127 | {error ? ( |
| frontend/app/(app)/customers/[customer_id]/page.tsx:133 | {!loading && profile ? ( |
| frontend/app/(app)/customers/[customer_id]/page.tsx:135 | <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_360px]"> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:143 | <CardContent className="grid gap-3 sm:grid-cols-2"> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:215 | <div className="overflow-x-auto rounded-lg border"> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:219 | <th className="px-4 py-3 font-medium">Date</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:220 | <th className="px-4 py-3 font-medium">Order</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:221 | <th className="px-4 py-3 font-medium">Invoice</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:222 | <th className="px-4 py-3 font-medium">Payment</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:223 | <th className="px-4 py-3 text-right font-medium">Total</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:233 | No purchases recorded for this customer. |
| frontend/app/(app)/customers/[customer_id]/page.tsx:279 | <div className="overflow-x-auto rounded-lg border"> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:283 | <th className="px-4 py-3 font-medium">Date</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:284 | <th className="px-4 py-3 font-medium">Order</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:285 | <th className="px-4 py-3 font-medium">Reason</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:286 | <th className="px-4 py-3 font-medium">Refund</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:287 | <th className="px-4 py-3 text-right font-medium">Amount</th> |
| frontend/app/(app)/customers/[customer_id]/page.tsx:297 | No returns recorded for this customer. |
| frontend/app/(app)/customers/[customer_id]/page.tsx:312 | {returnRecord.restock ? "Restocked" : "No restock"} |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /customers - Customer maintenance

Source: frontend/app/(app)/customers/page.tsx:1. Create/edit/archive; search name/phone/email; profile links.

API dependencies: GET/POST/PATCH /customers.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/customers/page.tsx:60 | const error = |
| frontend/app/(app)/customers/page.tsx:62 | (customersQuery.error instanceof Error ? customersQuery.error.message : null) |
| frontend/app/(app)/customers/page.tsx:146 | <Button onClick={openAddForm}> |
| frontend/app/(app)/customers/page.tsx:162 | {error ? ( |
| frontend/app/(app)/customers/page.tsx:170 | loading={customersQuery.isLoading} |
| frontend/app/(app)/customers/page.tsx:186 | onSubmit={handleSubmit} |
| frontend/app/(app)/customers/_components/archive-customer-dialog.tsx:40 | <Button type="button" variant="outline" onClick={onCancel}> |
| frontend/app/(app)/customers/_components/archive-customer-dialog.tsx:47 | onClick={onConfirm} |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:61 | aria-label="Close form" |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:62 | onClick={onClose} |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:69 | <form className="space-y-4" onSubmit={onSubmit}> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:70 | <div className="grid gap-4 sm:grid-cols-2"> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:72 | <Label htmlFor="name">Name</Label> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:83 | <Label htmlFor="phone">Phone</Label> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:93 | <Label htmlFor="email">Email</Label> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:104 | <Label htmlFor="address">Address</Label> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:114 | <Label htmlFor="customer-type">Customer Type</Label> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:127 | <option key={option} value={option}> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:134 | <Label htmlFor="notes">Notes</Label> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:146 | <Label htmlFor="status">Status</Label> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:156 | <option key={option} value={option}> |
| frontend/app/(app)/customers/_components/customer-form-dialog.tsx:172 | <Button type="button" variant="outline" onClick={onClose}> |
| frontend/app/(app)/customers/_components/customer-search.tsx:24 | placeholder="Search by name, phone, or email" |
| frontend/app/(app)/customers/_components/customer-table.tsx:26 | <div className="overflow-x-auto"> |
| frontend/app/(app)/customers/_components/customer-table.tsx:30 | <th className="px-4 py-3 font-medium">Name</th> |
| frontend/app/(app)/customers/_components/customer-table.tsx:31 | <th className="px-4 py-3 font-medium">Phone</th> |
| frontend/app/(app)/customers/_components/customer-table.tsx:32 | <th className="px-4 py-3 font-medium">Email</th> |
| frontend/app/(app)/customers/_components/customer-table.tsx:33 | <th className="px-4 py-3 font-medium">Status</th> |
| frontend/app/(app)/customers/_components/customer-table.tsx:34 | <th className="px-4 py-3 text-right font-medium">Actions</th> |
| frontend/app/(app)/customers/_components/customer-table.tsx:38 | {loading ? ( |
| frontend/app/(app)/customers/_components/customer-table.tsx:46 | Loading customers... |
| frontend/app/(app)/customers/_components/customer-table.tsx:56 | No customers match the current search. |
| frontend/app/(app)/customers/_components/customer-table.tsx:77 | href={`/customers/${customer.id}`} |
| frontend/app/(app)/customers/_components/customer-table.tsx:79 | aria-label={`View ${customer.name} profile`} |
| frontend/app/(app)/customers/_components/customer-table.tsx:86 | aria-label={`Edit ${customer.name}`} |
| frontend/app/(app)/customers/_components/customer-table.tsx:87 | onClick={() => onEdit(customer)} |
| frontend/app/(app)/customers/_components/customer-table.tsx:94 | aria-label={`Archive ${customer.name}`} |
| frontend/app/(app)/customers/_components/customer-table.tsx:99 | onClick={() => onArchive(customer)} |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /dashboard - Operational KPIs

Source: frontend/app/(app)/dashboard/page.tsx:1. Date presets/custom range; sales/order/quantity/refund/net/average/low stock cards.

API dependencies: GET /reports/dashboard.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/dashboard/page.tsx:45 | const error = |
| frontend/app/(app)/dashboard/page.tsx:46 | dashboardQuery.error instanceof Error ? dashboardQuery.error.message : null |
| frontend/app/(app)/dashboard/page.tsx:101 | {error ? ( |
| frontend/app/(app)/dashboard/page.tsx:110 | <KpiGrid cards={metricCards} loading={dashboardQuery.isLoading} /> |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:18 | const rangeLabels: Array<{ value: ReportRange; label: string }> = [ |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:19 | { value: "today", label: "Today" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:20 | { value: "yesterday", label: "Yesterday" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:21 | { value: "last_7_days", label: "Last 7 Days" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:22 | { value: "this_week", label: "This Week" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:23 | { value: "this_month", label: "This Month" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:24 | { value: "this_year", label: "This Year" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:25 | { value: "custom", label: "Custom" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:46 | onClick={() => changeRange(range.value)} |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:55 | <div className="grid gap-3 sm:grid-cols-2"> |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:57 | <Label htmlFor="report-start-date">Start</Label> |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:68 | <Label htmlFor="report-end-date">End</Label> |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:22 | loading?: boolean |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:25 | export function KpiGrid({ cards, loading = false }: KpiGridProps) { |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:27 | <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5"> |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:33 | <CardHeader className="grid-cols-[1fr_auto]"> |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:43 | {loading ? ( |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /inventory - Stock operations

Source: frontend/app/(app)/inventory/page.tsx:1. Product search/select, current stock, opening/received/adjustment/damaged/lost actions, low-stock list and movement history.

API dependencies: GET /products; inventory stock/movements/low-stock; POST opening-stock/receive/adjust.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/inventory/page.tsx:72 | (stockQuery.isLoading // movementsQuery.isLoading) |
| frontend/app/(app)/inventory/page.tsx:73 | const error = |
| frontend/app/(app)/inventory/page.tsx:75 | (productsQuery.error instanceof Error ? productsQuery.error.message : null) ?? |
| frontend/app/(app)/inventory/page.tsx:76 | (lowStockQuery.error instanceof Error ? lowStockQuery.error.message : null) ?? |
| frontend/app/(app)/inventory/page.tsx:77 | (stockQuery.error instanceof Error ? stockQuery.error.message : null) ?? |
| frontend/app/(app)/inventory/page.tsx:78 | (movementsQuery.error instanceof Error ? movementsQuery.error.message : null) |
| frontend/app/(app)/inventory/page.tsx:143 | href="/inventory/receipts" |
| frontend/app/(app)/inventory/page.tsx:151 | {error ? ( |
| frontend/app/(app)/inventory/page.tsx:157 | <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_360px]"> |
| frontend/app/(app)/inventory/page.tsx:175 | <div className="grid gap-3 sm:grid-cols-3"> |
| frontend/app/(app)/inventory/page.tsx:195 | {selectedProduct?.name ?? "No product selected"} |
| frontend/app/(app)/inventory/page.tsx:230 | onSubmit={handleSubmit} |
| frontend/app/(app)/inventory/page.tsx:245 | loading={loadingProduct} |
| frontend/app/(app)/inventory/page.tsx:262 | loading={lowStockQuery.isLoading} |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:49 | <form className="space-y-4" onSubmit={onSubmit}> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:50 | <div className="grid gap-4 sm:grid-cols-2"> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:52 | <Label htmlFor="movement-type">Action</Label> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:61 | <option value="opening">Opening Stock</option> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:62 | <option value="receive">Receive Stock</option> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:63 | <option value="adjustment_in">Adjustment In</option> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:64 | <option value="adjustment_out">Adjustment Out</option> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:65 | <option value="damaged">Damaged</option> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:66 | <option value="lost">Lost</option> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:70 | <Label htmlFor="quantity">Quantity</Label> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:84 | <Label htmlFor="reference">Reference</Label> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:87 | placeholder="Invoice, count, or reason" |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:95 | <Label htmlFor="notes">Notes</Label> |
| frontend/app/(app)/inventory/_components/inventory-action-form.tsx:99 | placeholder={ |
| frontend/app/(app)/inventory/_components/low-stock-list.tsx:33 | No low-stock products right now. |
| frontend/app/(app)/inventory/_components/low-stock-list.tsx:61 | onClick={() => onSelectProduct(product.id)} |
| frontend/app/(app)/inventory/_components/movement-history-table.tsx:41 | <div className="overflow-x-auto"> |
| frontend/app/(app)/inventory/_components/movement-history-table.tsx:45 | <th className="px-4 py-3 font-medium">Type</th> |
| frontend/app/(app)/inventory/_components/movement-history-table.tsx:46 | <th className="px-4 py-3 text-right font-medium">Quantity</th> |
| frontend/app/(app)/inventory/_components/movement-history-table.tsx:47 | <th className="px-4 py-3 font-medium">Reference</th> |
| frontend/app/(app)/inventory/_components/movement-history-table.tsx:48 | <th className="px-4 py-3 font-medium">Notes</th> |
| frontend/app/(app)/inventory/_components/movement-history-table.tsx:49 | <th className="px-4 py-3 font-medium">Created At</th> |
| frontend/app/(app)/inventory/_components/movement-history-table.tsx:53 | {loading ? ( |
| frontend/app/(app)/inventory/_components/movement-history-table.tsx:61 | Loading movements... |
| frontend/app/(app)/inventory/_components/movement-history-table.tsx:80 | No movements recorded for this product. |
| frontend/app/(app)/inventory/_components/product-selector.tsx:37 | <div className="grid gap-3 md:grid-cols-[minmax(220px,1fr)_minmax(260px,420px)]"> |
| frontend/app/(app)/inventory/_components/product-selector.tsx:45 | placeholder="Search products by name or SKU" |
| frontend/app/(app)/inventory/_components/product-selector.tsx:55 | <option value="">Select product</option> |
| frontend/app/(app)/inventory/_components/product-selector.tsx:57 | <option key={product.id} value={product.id}> |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /inventory/receipts - Supplier receiving

Source: frontend/app/(app)/inventory/receipts/page.tsx:1. Supplier/date/reference/notes; repeatable product/quantity/unit-cost rows; history/detail.

API dependencies: GET /products, /suppliers, /business/settings, /inventory/receipts; POST /inventory/receipts; GET /inventory/receipts/{id}.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/inventory/receipts/page.tsx:59 | const [loadingInitial, setLoadingInitial] = useState(true) |
| frontend/app/(app)/inventory/receipts/page.tsx:60 | const [loadingDetail, setLoadingDetail] = useState(false) |
| frontend/app/(app)/inventory/receipts/page.tsx:77 | setLoadingInitial(true) |
| frontend/app/(app)/inventory/receipts/page.tsx:107 | setLoadingInitial(false) |
| frontend/app/(app)/inventory/receipts/page.tsx:122 | setLoadingDetail(true) |
| frontend/app/(app)/inventory/receipts/page.tsx:134 | setLoadingDetail(false) |
| frontend/app/(app)/inventory/receipts/page.tsx:192 | {error ? ( |
| frontend/app/(app)/inventory/receipts/page.tsx:204 | <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(420px,520px)]"> |
| frontend/app/(app)/inventory/receipts/page.tsx:220 | error={formError} |
| frontend/app/(app)/inventory/receipts/page.tsx:226 | onSubmit={handleSubmit} |
| frontend/app/(app)/inventory/receipts/page.tsx:242 | loading={loadingInitial} |
| frontend/app/(app)/inventory/receipts/page.tsx:260 | loading={loadingDetail} |
| frontend/app/(app)/inventory/receipts/page.tsx:261 | error={detailError} |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-detail-panel.tsx:30 | Loading receipt detail... |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-detail-panel.tsx:54 | <div className="grid gap-3 sm:grid-cols-2"> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-detail-panel.tsx:87 | <div className="overflow-x-auto rounded-lg border"> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-detail-panel.tsx:91 | <th className="px-3 py-3 font-medium">Product</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-detail-panel.tsx:92 | <th className="px-3 py-3 font-medium">SKU</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-detail-panel.tsx:93 | <th className="px-3 py-3 text-right font-medium">Quantity</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-detail-panel.tsx:94 | <th className="px-3 py-3 text-right font-medium">Unit Cost</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-detail-panel.tsx:95 | <th className="px-3 py-3 text-right font-medium">Line Total</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:124 | <form className="space-y-4" onSubmit={onSubmit}> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:125 | <div className="grid gap-4 lg:grid-cols-2"> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:127 | <Label htmlFor="receipt-supplier">Supplier</Label> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:137 | <option value="">Select supplier</option> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:139 | <option key={supplier.id} value={supplier.id}> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:147 | <Label htmlFor="receipt-date">Receipt Date</Label> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:160 | <Label htmlFor="receipt-reference">Reference</Label> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:163 | placeholder="Supplier invoice number" |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:172 | <Label htmlFor="receipt-notes">Notes</Label> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:175 | placeholder="Optional receiving notes" |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:184 | <div className="overflow-x-auto rounded-lg border"> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:188 | <th className="px-3 py-3 font-medium">Product</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:189 | <th className="px-3 py-3 font-medium">Quantity</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:190 | <th className="px-3 py-3 font-medium">Unit Cost</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:191 | <th className="px-3 py-3 text-right font-medium">Line Total</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:192 | <th className="px-3 py-3 text-right font-medium">Remove</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:207 | <option value="">Select product</option> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:209 | <option key={product.id} value={product.id}> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:250 | aria-label="Remove receipt item" |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:252 | onClick={() => removeItem(index)} |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:264 | <Button type="button" variant="outline" onClick={addItem}> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx:277 | {error ? ( |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:29 | <div className="overflow-x-auto rounded-lg border"> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:33 | <th className="px-4 py-3 font-medium">Receipt Date</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:34 | <th className="px-4 py-3 font-medium">Supplier</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:35 | <th className="px-4 py-3 font-medium">Reference</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:36 | <th className="px-4 py-3 text-right font-medium">Total</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:37 | <th className="px-4 py-3 font-medium">Status</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:38 | <th className="px-4 py-3 font-medium">Created</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:39 | <th className="px-4 py-3 text-right font-medium">Action</th> |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:43 | {loading ? ( |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:51 | Loading stock receipts... |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:61 | No supplier receipts have been recorded yet. |
| frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx:90 | onClick={() => onView(receipt)} |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /invoices/[invoice_id] - Invoice document

Source: frontend/app/(app)/invoices/[invoice_id]/page.tsx:1. Business/customer/items/totals/payment; print and PDF download.

API dependencies: GET /invoices/{id}; GET /invoices/{id}/pdf.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:28 | tax_label: string |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:103 | const [loading, setLoading] = useState(true) |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:111 | setLoading(true) |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:140 | setLoading(false) |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:157 | Loading invoice... |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:239 | onClick={downloadPdf} |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:242 | {downloading ? "Downloading..." : "Download PDF"} |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:244 | <Button type="button" onClick={() => window.print()}> |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:299 | <section className="grid gap-4 md:grid-cols-2"> |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:354 | <div className="overflow-x-auto"> |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:358 | <th className="px-4 py-3 font-medium">Item</th> |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:359 | <th className="px-4 py-3 text-right font-medium">Qty</th> |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:360 | <th className="px-4 py-3 text-right font-medium"> |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:363 | <th className="px-4 py-3 text-right font-medium"> |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:366 | <th className="px-4 py-3 text-right font-medium"> |
| frontend/app/(app)/invoices/[invoice_id]/page.tsx:369 | <th className="px-4 py-3 text-right font-medium"> |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /invoices - Invoice search

Source: frontend/app/(app)/invoices/page.tsx:1. Invoice/order/customer-name search, start/end date, reset, details.

API dependencies: GET /invoices; GET /business/settings.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/invoices/page.tsx:122 | const error = |
| frontend/app/(app)/invoices/page.tsx:123 | invoicesQuery.error instanceof Error ? invoicesQuery.error.message : null |
| frontend/app/(app)/invoices/page.tsx:148 | <div className="grid gap-3 lg:grid-cols-[minmax(220px,1fr)_160px_160px_auto] lg:items-end"> |
| frontend/app/(app)/invoices/page.tsx:150 | <Label htmlFor="invoice-search">Search</Label> |
| frontend/app/(app)/invoices/page.tsx:161 | placeholder="Invoice, order, or customer" |
| frontend/app/(app)/invoices/page.tsx:167 | <Label htmlFor="invoice-start-date">Start Date</Label> |
| frontend/app/(app)/invoices/page.tsx:177 | <Label htmlFor="invoice-end-date">End Date</Label> |
| frontend/app/(app)/invoices/page.tsx:189 | onClick={clearFilters} |
| frontend/app/(app)/invoices/page.tsx:197 | {error ? ( |
| frontend/app/(app)/invoices/page.tsx:203 | <div className="overflow-x-auto rounded-lg border"> |
| frontend/app/(app)/invoices/page.tsx:207 | <th className="px-3 py-2 font-medium">Invoice</th> |
| frontend/app/(app)/invoices/page.tsx:208 | <th className="px-3 py-2 font-medium">Date</th> |
| frontend/app/(app)/invoices/page.tsx:209 | <th className="px-3 py-2 font-medium">Customer</th> |
| frontend/app/(app)/invoices/page.tsx:210 | <th className="px-3 py-2 font-medium">Total</th> |
| frontend/app/(app)/invoices/page.tsx:211 | <th className="px-3 py-2 font-medium">Payment</th> |
| frontend/app/(app)/invoices/page.tsx:212 | <th className="px-3 py-2 text-right font-medium">Action</th> |
| frontend/app/(app)/invoices/page.tsx:216 | {invoicesQuery.isLoading ? ( |
| frontend/app/(app)/invoices/page.tsx:222 | Loading invoices... |
| frontend/app/(app)/invoices/page.tsx:230 | <span>No invoices match these filters.</span> |
| frontend/app/(app)/invoices/page.tsx:260 | href={`/invoices/${invoice.id}`} |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /orders - Completed orders

Source: frontend/app/(app)/orders/page.tsx:1. Order table and detail with payment/invoice links; no quote/order drafting.

API dependencies: GET /orders and /orders/{id}; GET /products and /customers.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/orders/page.tsx:45 | const error = |
| frontend/app/(app)/orders/page.tsx:46 | (ordersQuery.error instanceof Error ? ordersQuery.error.message : null) ?? |
| frontend/app/(app)/orders/page.tsx:47 | (productsQuery.error instanceof Error ? productsQuery.error.message : null) ?? |
| frontend/app/(app)/orders/page.tsx:48 | (customersQuery.error instanceof Error ? customersQuery.error.message : null) |
| frontend/app/(app)/orders/page.tsx:50 | orderDetailQuery.error instanceof Error ? orderDetailQuery.error.message : null |
| frontend/app/(app)/orders/page.tsx:74 | {error ? ( |
| frontend/app/(app)/orders/page.tsx:80 | <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(420px,520px)]"> |
| frontend/app/(app)/orders/page.tsx:93 | loading={ordersQuery.isLoading} |
| frontend/app/(app)/orders/page.tsx:111 | loading={orderDetailQuery.isLoading} |
| frontend/app/(app)/orders/page.tsx:112 | error={detailError} |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:34 | Loading order detail... |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:80 | href={`/invoices/${order.invoice.id}`} |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:95 | <div className="overflow-x-auto"> |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:99 | <th className="px-4 py-3 font-medium">Product</th> |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:100 | <th className="px-4 py-3 text-right font-medium">Qty</th> |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:101 | <th className="px-4 py-3 text-right font-medium">Unit</th> |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:102 | <th className="px-4 py-3 text-right font-medium">Discount</th> |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:103 | <th className="px-4 py-3 text-right font-medium">Tax</th> |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:104 | <th className="px-4 py-3 text-right font-medium">Line Total</th> |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:135 | <div className="grid gap-4 md:grid-cols-2"> |
| frontend/app/(app)/orders/_components/order-detail-panel.tsx:187 | <p className="text-muted-foreground">No payment recorded.</p> |
| frontend/app/(app)/orders/_components/orders-table.tsx:31 | <div className="overflow-x-auto"> |
| frontend/app/(app)/orders/_components/orders-table.tsx:35 | <th className="px-4 py-3 font-medium">Order</th> |
| frontend/app/(app)/orders/_components/orders-table.tsx:36 | <th className="px-4 py-3 font-medium">Date</th> |
| frontend/app/(app)/orders/_components/orders-table.tsx:37 | <th className="px-4 py-3 font-medium">Customer</th> |
| frontend/app/(app)/orders/_components/orders-table.tsx:38 | <th className="px-4 py-3 text-right font-medium">Total</th> |
| frontend/app/(app)/orders/_components/orders-table.tsx:39 | <th className="px-4 py-3 font-medium">Status</th> |
| frontend/app/(app)/orders/_components/orders-table.tsx:40 | <th className="px-4 py-3 text-right font-medium">Action</th> |
| frontend/app/(app)/orders/_components/orders-table.tsx:44 | {loading ? ( |
| frontend/app/(app)/orders/_components/orders-table.tsx:52 | Loading orders... |
| frontend/app/(app)/orders/_components/orders-table.tsx:62 | No orders have been recorded yet. |
| frontend/app/(app)/orders/_components/orders-table.tsx:74 | onClick={() => onSelectOrder(order)} |
| frontend/app/(app)/orders/_components/orders-table.tsx:81 | href={`/invoices/${order.invoice.id}`} |
| frontend/app/(app)/orders/_components/orders-table.tsx:83 | onClick={(event) => event.stopPropagation()} |
| frontend/app/(app)/orders/_components/orders-table.tsx:109 | href={`/invoices/${order.invoice.id}`} |
| frontend/app/(app)/orders/_components/orders-table.tsx:114 | onClick={(event) => event.stopPropagation()} |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /pos - Checkout

Source: frontend/app/(app)/pos/page.tsx:1. Name/SKU product picker; +/- cart/remove; customer, discount, method/reference, checkout confirmation.

API dependencies: GET /products, /customers; POST /checkout.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/pos/page.tsx:58 | const loading = productsQuery.isLoading // customersQuery.isLoading |
| frontend/app/(app)/pos/page.tsx:59 | const error = |
| frontend/app/(app)/pos/page.tsx:60 | (productsQuery.error instanceof Error ? productsQuery.error.message : null) ?? |
| frontend/app/(app)/pos/page.tsx:61 | (customersQuery.error instanceof Error ? customersQuery.error.message : null) |
| frontend/app/(app)/pos/page.tsx:189 | {error ? ( |
| frontend/app/(app)/pos/page.tsx:197 | <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_420px]"> |
| frontend/app/(app)/pos/page.tsx:209 | loading={loading} |
| frontend/app/(app)/pos/_components/cart-panel.tsx:77 | aria-label={`Remove ${item.product.name}`} |
| frontend/app/(app)/pos/_components/cart-panel.tsx:78 | onClick={() => onRemove(item.product.id)} |
| frontend/app/(app)/pos/_components/cart-panel.tsx:89 | aria-label={`Decrease ${item.product.name}`} |
| frontend/app/(app)/pos/_components/cart-panel.tsx:90 | onClick={() => onDecrease(item.product.id)} |
| frontend/app/(app)/pos/_components/cart-panel.tsx:101 | aria-label={`Increase ${item.product.name}`} |
| frontend/app/(app)/pos/_components/cart-panel.tsx:102 | onClick={() => onIncrease(item.product.id)} |
| frontend/app/(app)/pos/_components/cart-panel.tsx:118 | <Label htmlFor="customer">Customer</Label> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:125 | <option value="">Walk-in customer</option> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:127 | <option key={customer.id} value={customer.id}> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:134 | <Label htmlFor="discount">Discount amount</Label> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:144 | <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-1"> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:146 | <Label htmlFor="payment-method">Payment method</Label> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:155 | <option value="cash">Cash</option> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:156 | <option value="card">Card</option> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:157 | <option value="other">Other</option> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:161 | <Label htmlFor="payment-reference">Payment reference</Label> |
| frontend/app/(app)/pos/_components/cart-panel.tsx:191 | onClick={onCheckout} |
| frontend/app/(app)/pos/_components/checkout-summary.tsx:22 | <div className="mt-3 grid gap-2 sm:grid-cols-3"> |
| frontend/app/(app)/pos/_components/product-picker.tsx:47 | placeholder="Search products by name or SKU" |
| frontend/app/(app)/pos/_components/product-picker.tsx:53 | <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3"> |
| frontend/app/(app)/pos/_components/product-picker.tsx:54 | {loading ? ( |
| frontend/app/(app)/pos/_components/product-picker.tsx:60 | No products match your search. |
| frontend/app/(app)/pos/_components/product-picker.tsx:69 | onClick={() => onAddProduct(product)} |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /products - Product/category maintenance

Source: frontend/app/(app)/products/page.tsx:1. Create/edit/archive products; name/SKU search, category/status filters; inline category manager.

API dependencies: GET/POST/PATCH /products and /categories; GET /business/settings.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/products/page.tsx:80 | const error = |
| frontend/app/(app)/products/page.tsx:82 | (productsQuery.error instanceof Error ? productsQuery.error.message : null) ?? |
| frontend/app/(app)/products/page.tsx:83 | (categoriesQuery.error instanceof Error |
| frontend/app/(app)/products/page.tsx:235 | <Button onClick={openAddForm}> |
| frontend/app/(app)/products/page.tsx:259 | {error ? ( |
| frontend/app/(app)/products/page.tsx:268 | loading={productsQuery.isLoading} |
| frontend/app/(app)/products/page.tsx:304 | onSubmit={handleSubmit} |
| frontend/app/(app)/products/_components/category-manager.tsx:62 | <form className="flex gap-2" onSubmit={handleCreate}> |
| frontend/app/(app)/products/_components/category-manager.tsx:65 | placeholder="New category name" |
| frontend/app/(app)/products/_components/category-manager.tsx:78 | <th className="px-4 py-3 font-medium">Name</th> |
| frontend/app/(app)/products/_components/category-manager.tsx:79 | <th className="px-4 py-3 font-medium">Status</th> |
| frontend/app/(app)/products/_components/category-manager.tsx:80 | <th className="px-4 py-3 text-right font-medium">Actions</th> |
| frontend/app/(app)/products/_components/category-manager.tsx:90 | No categories have been added yet. |
| frontend/app/(app)/products/_components/category-manager.tsx:125 | aria-label={`Save ${category.name}`} |
| frontend/app/(app)/products/_components/category-manager.tsx:127 | onClick={() => handleUpdate(category)} |
| frontend/app/(app)/products/_components/category-manager.tsx:139 | aria-label="Cancel category edit" |
| frontend/app/(app)/products/_components/category-manager.tsx:140 | onClick={() => { |
| frontend/app/(app)/products/_components/category-manager.tsx:154 | aria-label={`Edit ${category.name}`} |
| frontend/app/(app)/products/_components/category-manager.tsx:155 | onClick={() => { |
| frontend/app/(app)/products/_components/category-manager.tsx:166 | aria-label={`Archive ${category.name}`} |
| frontend/app/(app)/products/_components/category-manager.tsx:170 | onClick={() => confirmArchive(category)} |
| frontend/app/(app)/products/_components/product-filters.tsx:28 | <div className="grid gap-3 md:grid-cols-[minmax(220px,1fr)_220px_180px]"> |
| frontend/app/(app)/products/_components/product-filters.tsx:36 | placeholder="Search name or SKU" |
| frontend/app/(app)/products/_components/product-filters.tsx:46 | <option value="all">All categories</option> |
| frontend/app/(app)/products/_components/product-filters.tsx:48 | <option key={category.id} value={category.id}> |
| frontend/app/(app)/products/_components/product-filters.tsx:58 | <option value="all">All statuses</option> |
| frontend/app/(app)/products/_components/product-filters.tsx:60 | <option key={option} value={option}> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:63 | aria-label="Close form" |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:64 | onClick={onClose} |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:71 | <form className="space-y-4" onSubmit={onSubmit}> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:72 | <div className="grid gap-4 sm:grid-cols-2"> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:74 | <Label htmlFor="name">Name</Label> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:85 | <Label htmlFor="sku">SKU</Label> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:96 | <Label htmlFor="category">Category</Label> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:106 | <option value="" disabled> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:110 | <option key={category.id} value={category.id}> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:117 | <Label htmlFor="barcode">Barcode</Label> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:128 | <Label htmlFor="cost-price">Cost price</Label> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:142 | <Label htmlFor="selling-price">Selling price</Label> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:159 | <Label htmlFor="tax-rate">Tax rate</Label> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:173 | <Label htmlFor="low-stock">Low stock threshold</Label> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:191 | <Label htmlFor="status">Status</Label> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:201 | <option key={option} value={option}> |
| frontend/app/(app)/products/_components/product-form-dialog.tsx:217 | <Button type="button" variant="outline" onClick={onClose}> |
| frontend/app/(app)/products/_components/product-table.tsx:40 | <div className="overflow-x-auto"> |
| frontend/app/(app)/products/_components/product-table.tsx:44 | <th className="px-4 py-3 font-medium">Name</th> |
| frontend/app/(app)/products/_components/product-table.tsx:45 | <th className="px-4 py-3 font-medium">SKU</th> |
| frontend/app/(app)/products/_components/product-table.tsx:46 | <th className="px-4 py-3 font-medium">Category</th> |
| frontend/app/(app)/products/_components/product-table.tsx:47 | <th className="px-4 py-3 text-right font-medium">Cost Price</th> |
| frontend/app/(app)/products/_components/product-table.tsx:48 | <th className="px-4 py-3 text-right font-medium"> |
| frontend/app/(app)/products/_components/product-table.tsx:51 | <th className="px-4 py-3 font-medium">Status</th> |
| frontend/app/(app)/products/_components/product-table.tsx:52 | <th className="px-4 py-3 text-right font-medium">Actions</th> |
| frontend/app/(app)/products/_components/product-table.tsx:56 | {loading ? ( |
| frontend/app/(app)/products/_components/product-table.tsx:64 | Loading products... |
| frontend/app/(app)/products/_components/product-table.tsx:74 | No products match the current filters. |
| frontend/app/(app)/products/_components/product-table.tsx:103 | aria-label={`Edit ${product.name}`} |
| frontend/app/(app)/products/_components/product-table.tsx:104 | onClick={() => onEdit(product)} |
| frontend/app/(app)/products/_components/product-table.tsx:111 | aria-label={`Archive ${product.name}`} |
| frontend/app/(app)/products/_components/product-table.tsx:116 | onClick={() => setProductToArchive(product)} |
| frontend/app/(app)/products/_components/product-table.tsx:161 | onClick={() => { |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /reports - Reports

Source: frontend/app/(app)/reports/page.tsx:1. Sales/products/customers/returns/inventory tabs and date filters; tables.

API dependencies: GET /reports/sales, /products, /customers, /returns, /inventory.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/reports/page.tsx:55 | label: string |
| frontend/app/(app)/reports/page.tsx:58 | { value: "sales", label: "Sales", icon: BadgeDollarSign }, |
| frontend/app/(app)/reports/page.tsx:59 | { value: "products", label: "Products", icon: PackageSearch }, |
| frontend/app/(app)/reports/page.tsx:60 | { value: "inventory", label: "Inventory", icon: Boxes }, |
| frontend/app/(app)/reports/page.tsx:61 | { value: "customers", label: "Customers", icon: Users }, |
| frontend/app/(app)/reports/page.tsx:62 | { value: "returns", label: "Returns", icon: RotateCcw }, |
| frontend/app/(app)/reports/page.tsx:103 | const error = |
| frontend/app/(app)/reports/page.tsx:104 | reportQuery.error instanceof Error ? reportQuery.error.message : null |
| frontend/app/(app)/reports/page.tsx:126 | onClick={() => setActiveTab(tab.value)} |
| frontend/app/(app)/reports/page.tsx:135 | {error ? ( |
| frontend/app/(app)/reports/page.tsx:144 | {!activeReport && reportQuery.isLoading ? ( |
| frontend/app/(app)/reports/_components/customers-section.tsx:13 | <div className="grid gap-4 xl:grid-cols-2"> |
| frontend/app/(app)/reports/_components/customers-section.tsx:18 | emptyText="No named customer spend found for this range." |
| frontend/app/(app)/reports/_components/customers-section.tsx:20 | { header: "Customer", cell: (row) => row.name }, |
| frontend/app/(app)/reports/_components/customers-section.tsx:22 | header: "Spend", |
| frontend/app/(app)/reports/_components/customers-section.tsx:33 | emptyText="No named customer orders found for this range." |
| frontend/app/(app)/reports/_components/customers-section.tsx:35 | { header: "Customer", cell: (row) => row.name }, |
| frontend/app/(app)/reports/_components/customers-section.tsx:37 | header: "Orders", |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:18 | const rangeLabels: Array<{ value: ReportRange; label: string }> = [ |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:19 | { value: "today", label: "Today" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:20 | { value: "yesterday", label: "Yesterday" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:21 | { value: "last_7_days", label: "Last 7 Days" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:22 | { value: "this_week", label: "This Week" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:23 | { value: "this_month", label: "This Month" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:24 | { value: "this_year", label: "This Year" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:25 | { value: "custom", label: "Custom" }, |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:46 | onClick={() => changeRange(range.value)} |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:55 | <div className="grid gap-3 sm:grid-cols-2"> |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:57 | <Label htmlFor="report-start-date">Start</Label> |
| frontend/app/(app)/reports/_components/date-range-filter.tsx:68 | <Label htmlFor="report-end-date">End</Label> |
| frontend/app/(app)/reports/_components/inventory-section.tsx:35 | emptyText="No active products found." |
| frontend/app/(app)/reports/_components/inventory-section.tsx:37 | { header: "Product", cell: (row) => row.name }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:38 | { header: "SKU", cell: (row) => row.sku }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:40 | header: "Current Stock", |
| frontend/app/(app)/reports/_components/inventory-section.tsx:45 | header: "Threshold", |
| frontend/app/(app)/reports/_components/inventory-section.tsx:49 | { header: "Status", cell: (row) => row.status }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:57 | emptyText="No inventory value rows found." |
| frontend/app/(app)/reports/_components/inventory-section.tsx:59 | { header: "Product", cell: (row) => row.name }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:60 | { header: "SKU", cell: (row) => row.sku }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:62 | header: "Stock", |
| frontend/app/(app)/reports/_components/inventory-section.tsx:67 | header: "Cost", |
| frontend/app/(app)/reports/_components/inventory-section.tsx:72 | header: "Value", |
| frontend/app/(app)/reports/_components/inventory-section.tsx:83 | emptyText="No inventory movements found." |
| frontend/app/(app)/reports/_components/inventory-section.tsx:85 | { header: "Date", cell: (row) => formatDateTime(row.date) }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:86 | { header: "Product", cell: (row) => row.product_name }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:87 | { header: "SKU", cell: (row) => row.sku }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:88 | { header: "Type", cell: (row) => movementLabel(row.movement_type) }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:90 | header: "Quantity", |
| frontend/app/(app)/reports/_components/inventory-section.tsx:94 | { header: "Reference", cell: (row) => row.reference ?? "-" }, |
| frontend/app/(app)/reports/_components/inventory-section.tsx:95 | { header: "Notes", cell: (row) => row.notes ?? "-" }, |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:22 | loading?: boolean |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:25 | export function KpiGrid({ cards, loading = false }: KpiGridProps) { |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:27 | <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5"> |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:33 | <CardHeader className="grid-cols-[1fr_auto]"> |
| frontend/app/(app)/reports/_components/kpi-grid.tsx:43 | {loading ? ( |
| frontend/app/(app)/reports/_components/products-section.tsx:17 | <div className="grid gap-4 xl:grid-cols-2"> |
| frontend/app/(app)/reports/_components/products-section.tsx:22 | emptyText="No product sales found for this range." |
| frontend/app/(app)/reports/_components/products-section.tsx:24 | { header: "Product", cell: (row) => row.name }, |
| frontend/app/(app)/reports/_components/products-section.tsx:25 | { header: "SKU", cell: (row) => row.sku }, |
| frontend/app/(app)/reports/_components/products-section.tsx:27 | header: "Quantity", |
| frontend/app/(app)/reports/_components/products-section.tsx:38 | emptyText="No product revenue found for this range." |
| frontend/app/(app)/reports/_components/products-section.tsx:40 | { header: "Product", cell: (row) => row.name }, |
| frontend/app/(app)/reports/_components/products-section.tsx:41 | { header: "SKU", cell: (row) => row.sku }, |
| frontend/app/(app)/reports/_components/products-section.tsx:43 | header: "Revenue", |
| frontend/app/(app)/reports/_components/products-section.tsx:55 | emptyText="No low-stock products right now." |
| frontend/app/(app)/reports/_components/products-section.tsx:57 | { header: "Product", cell: (row) => row.name }, |
| frontend/app/(app)/reports/_components/products-section.tsx:58 | { header: "SKU", cell: (row) => row.sku }, |
| frontend/app/(app)/reports/_components/products-section.tsx:60 | header: "Current Stock", |
| frontend/app/(app)/reports/_components/products-section.tsx:65 | header: "Threshold", |
| frontend/app/(app)/reports/_components/report-table.tsx:14 | header: string |
| frontend/app/(app)/reports/_components/report-table.tsx:42 | <div className="overflow-x-auto"> |
| frontend/app/(app)/reports/_components/report-table.tsx:47 | <th |
| frontend/app/(app)/reports/_components/returns-section.tsx:41 | emptyText="No returns found for this range." |
| frontend/app/(app)/reports/_components/returns-section.tsx:43 | { header: "Date", cell: (row) => formatDate(row.date) }, |
| frontend/app/(app)/reports/_components/returns-section.tsx:45 | header: "Returns", |
| frontend/app/(app)/reports/_components/returns-section.tsx:50 | header: "Refunds", |
| frontend/app/(app)/reports/_components/sales-section.tsx:23 | emptyText="No sales found for this range." |
| frontend/app/(app)/reports/_components/sales-section.tsx:26 | header: "Date", |
| frontend/app/(app)/reports/_components/sales-section.tsx:30 | header: "Orders", |
| frontend/app/(app)/reports/_components/sales-section.tsx:35 | header: "Total Sales", |
| frontend/app/(app)/reports/_components/sales-section.tsx:42 | <div className="grid gap-4 xl:grid-cols-2"> |
| frontend/app/(app)/reports/_components/sales-section.tsx:47 | emptyText="No payments found for this range." |
| frontend/app/(app)/reports/_components/sales-section.tsx:50 | header: "Method", |
| frontend/app/(app)/reports/_components/sales-section.tsx:56 | header: "Count", |
| frontend/app/(app)/reports/_components/sales-section.tsx:61 | header: "Amount", |
| frontend/app/(app)/reports/_components/sales-section.tsx:72 | emptyText="No orders found for this range." |
| frontend/app/(app)/reports/_components/sales-section.tsx:75 | header: "Order", |
| frontend/app/(app)/reports/_components/sales-section.tsx:79 | header: "Created", |
| frontend/app/(app)/reports/_components/sales-section.tsx:83 | header: "Status", |
| frontend/app/(app)/reports/_components/sales-section.tsx:89 | header: "Total", |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /returns - Sale return/refund

Source: frontend/app/(app)/returns/page.tsx:1. Completed-order selection, item selection/quantity, reason, restock, refund method/reference; history/detail.

API dependencies: GET /orders, /orders/{id}, /products, /returns, /returns/{id}; POST /returns.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/returns/page.tsx:53 | const [loadingOrder, setLoadingOrder] = useState(false) |
| frontend/app/(app)/returns/page.tsx:54 | const [loadingReturn, setLoadingReturn] = useState(false) |
| frontend/app/(app)/returns/page.tsx:69 | const loading = ordersQuery.isLoading // productsQuery.isLoading // returnsQuery.isLoading |
| frontend/app/(app)/returns/page.tsx:70 | const error = |
| frontend/app/(app)/returns/page.tsx:71 | (ordersQuery.error instanceof Error ? ordersQuery.error.message : null) ?? |
| frontend/app/(app)/returns/page.tsx:72 | (productsQuery.error instanceof Error ? productsQuery.error.message : null) ?? |
| frontend/app/(app)/returns/page.tsx:73 | (returnsQuery.error instanceof Error ? returnsQuery.error.message : null) |
| frontend/app/(app)/returns/page.tsx:120 | setLoadingOrder(true) |
| frontend/app/(app)/returns/page.tsx:142 | setLoadingOrder(false) |
| frontend/app/(app)/returns/page.tsx:283 | setLoadingReturn(true) |
| frontend/app/(app)/returns/page.tsx:298 | setLoadingReturn(false) |
| frontend/app/(app)/returns/page.tsx:311 | {error ? ( |
| frontend/app/(app)/returns/page.tsx:356 | onSubmit={submitReturn} |
| frontend/app/(app)/returns/page.tsx:361 | <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(420px,520px)]"> |
| frontend/app/(app)/returns/page.tsx:373 | loading={loading} |
| frontend/app/(app)/returns/page.tsx:390 | loading={loadingReturn} |
| frontend/app/(app)/returns/page.tsx:391 | error={detailError} |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:72 | <div className="grid gap-3 md:grid-cols-[minmax(0,1fr)_180px]"> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:74 | <Label htmlFor="return-order">Completed order</Label> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:81 | <option value="">Select an order</option> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:85 | <option key={orderSummary.id} value={orderSummary.id}> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:95 | <Label htmlFor="restock">Restock</Label> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:102 | <option value="yes">Yes</option> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:103 | <option value="no">No</option> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:110 | Loading order detail... |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:125 | <div className="overflow-x-auto"> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:129 | <th className="px-4 py-3 font-medium">Return</th> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:130 | <th className="px-4 py-3 font-medium">Product</th> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:131 | <th className="px-4 py-3 text-right font-medium"> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:134 | <th className="px-4 py-3 text-right font-medium"> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:137 | <th className="px-4 py-3 text-right font-medium"> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:140 | <th className="px-4 py-3 text-right font-medium"> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:201 | <div className="grid gap-3 md:grid-cols-2"> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:203 | <Label htmlFor="return-reason">Reason</Label> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:211 | <Label htmlFor="refund-method">Refund method</Label> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:222 | <option value="cash">Cash</option> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:223 | <option value="card">Card</option> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:224 | <option value="other">Other</option> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:228 | <Label htmlFor="refund-reference">Refund reference</Label> |
| frontend/app/(app)/returns/_components/return-create-panel.tsx:240 | onClick={onSubmit} |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:30 | Loading return detail... |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:64 | <div className="grid gap-4 md:grid-cols-2"> |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:113 | <div className="overflow-x-auto"> |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:117 | <th className="px-4 py-3 font-medium">Product</th> |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:118 | <th className="px-4 py-3 text-right font-medium">Qty</th> |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:119 | <th className="px-4 py-3 text-right font-medium">Unit</th> |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:120 | <th className="px-4 py-3 text-right font-medium">Discount</th> |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:121 | <th className="px-4 py-3 text-right font-medium">Tax</th> |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:122 | <th className="px-4 py-3 text-right font-medium">Refund</th> |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:153 | <div className="grid gap-4 md:grid-cols-2"> |
| frontend/app/(app)/returns/_components/return-detail-panel.tsx:188 | <p className="text-muted-foreground">No invoice recorded.</p> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:27 | <div className="overflow-x-auto"> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:31 | <th className="px-4 py-3 font-medium">Return</th> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:32 | <th className="px-4 py-3 font-medium">Order</th> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:33 | <th className="px-4 py-3 font-medium">Reason</th> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:34 | <th className="px-4 py-3 font-medium">Restock</th> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:35 | <th className="px-4 py-3 text-right font-medium">Refund</th> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:36 | <th className="px-4 py-3 font-medium">Method</th> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:37 | <th className="px-4 py-3 font-medium">Status</th> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:38 | <th className="px-4 py-3 font-medium">Created</th> |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:42 | {loading ? ( |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:50 | Loading returns... |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:60 | No returns have been recorded yet. |
| frontend/app/(app)/returns/_components/returns-history-table.tsx:72 | onClick={() => onSelectReturn(returnSummary)} |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /settings - Company configuration

Source: frontend/app/(app)/settings/page.tsx:1. Name/logo URL/contact/currency/default tax/tax label/invoice prefix/name/details; save.

API dependencies: GET/PATCH /business/settings.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/settings/page.tsx:31 | const [loading, setLoading] = useState(true) |
| frontend/app/(app)/settings/page.tsx:41 | setLoading(true) |
| frontend/app/(app)/settings/page.tsx:60 | setLoading(false) |
| frontend/app/(app)/settings/page.tsx:154 | Loading business settings... |
| frontend/app/(app)/settings/page.tsx:174 | {error ? ( |
| frontend/app/(app)/settings/page.tsx:192 | <form className="space-y-4" onSubmit={handleSubmit}> |
| frontend/app/(app)/settings/page.tsx:203 | <CardContent className="grid gap-4 md:grid-cols-2"> |
| frontend/app/(app)/settings/page.tsx:214 | placeholder="https://... or /logo.png" |
| frontend/app/(app)/settings/page.tsx:271 | <CardContent className="grid gap-4 md:grid-cols-2"> |
| frontend/app/(app)/settings/page.tsx:307 | <CardContent className="grid gap-4 md:grid-cols-2"> |
| frontend/app/(app)/settings/page.tsx:361 | label: string |
| frontend/app/(app)/settings/page.tsx:368 | <Label htmlFor={htmlFor}>{label}</Label> |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /settings/users - User directory/creation

Source: frontend/app/(app)/settings/users/page.tsx:1. Name/email/password/role creation; list name/role/status/created. No edit/deactivate flow.

API dependencies: GET /users, /my-roles; POST /users.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/settings/users/page.tsx:73 | const [loading, setLoading] = useState(true) |
| frontend/app/(app)/settings/users/page.tsx:88 | setLoading(true) |
| frontend/app/(app)/settings/users/page.tsx:110 | setLoading(false) |
| frontend/app/(app)/settings/users/page.tsx:165 | {error ? ( |
| frontend/app/(app)/settings/users/page.tsx:177 | <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_420px]"> |
| frontend/app/(app)/settings/users/page.tsx:184 | <div className="overflow-x-auto rounded-lg border"> |
| frontend/app/(app)/settings/users/page.tsx:188 | <th className="px-4 py-3 font-medium">Name</th> |
| frontend/app/(app)/settings/users/page.tsx:189 | <th className="px-4 py-3 font-medium">Role</th> |
| frontend/app/(app)/settings/users/page.tsx:190 | <th className="px-4 py-3 font-medium">Status</th> |
| frontend/app/(app)/settings/users/page.tsx:191 | <th className="px-4 py-3 font-medium">Created</th> |
| frontend/app/(app)/settings/users/page.tsx:195 | {loading ? ( |
| frontend/app/(app)/settings/users/page.tsx:198 | Loading users... |
| frontend/app/(app)/settings/users/page.tsx:204 | No users found. |
| frontend/app/(app)/settings/users/page.tsx:233 | <form className="space-y-4" onSubmit={createUser}> |
| frontend/app/(app)/settings/users/page.tsx:235 | <Label htmlFor="user-name">Name</Label> |
| frontend/app/(app)/settings/users/page.tsx:244 | <Label htmlFor="user-email">Email</Label> |
| frontend/app/(app)/settings/users/page.tsx:254 | <Label htmlFor="user-password">Password</Label> |
| frontend/app/(app)/settings/users/page.tsx:265 | <Label htmlFor="user-role">Role</Label> |
| frontend/app/(app)/settings/users/page.tsx:274 | <option key={role.id} value={role.id}> |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /suppliers - Supplier maintenance

Source: frontend/app/(app)/suppliers/page.tsx:1. Create/edit/archive supplier; no dedicated search filter.

API dependencies: GET/POST/PATCH /suppliers.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/(app)/suppliers/page.tsx:49 | const error = |
| frontend/app/(app)/suppliers/page.tsx:51 | (suppliersQuery.error instanceof Error ? suppliersQuery.error.message : null) |
| frontend/app/(app)/suppliers/page.tsx:125 | <Button onClick={openAddForm}> |
| frontend/app/(app)/suppliers/page.tsx:139 | {error ? ( |
| frontend/app/(app)/suppliers/page.tsx:147 | loading={suppliersQuery.isLoading} |
| frontend/app/(app)/suppliers/page.tsx:163 | onSubmit={handleSubmit} |
| frontend/app/(app)/suppliers/_components/archive-supplier-dialog.tsx:40 | <Button type="button" variant="outline" onClick={onCancel}> |
| frontend/app/(app)/suppliers/_components/archive-supplier-dialog.tsx:47 | onClick={onConfirm} |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:60 | aria-label="Close form" |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:61 | onClick={onClose} |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:68 | <form className="space-y-4" onSubmit={onSubmit}> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:69 | <div className="grid gap-4 sm:grid-cols-2"> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:71 | <Label htmlFor="name">Name</Label> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:82 | <Label htmlFor="contact-person">Contact person</Label> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:96 | <Label htmlFor="phone">Phone</Label> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:107 | <Label htmlFor="email">Email</Label> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:119 | <Label htmlFor="address">Address</Label> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:130 | <Label htmlFor="notes">Notes</Label> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:142 | <Label htmlFor="status">Status</Label> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:152 | <option key={option} value={option}> |
| frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx:168 | <Button type="button" variant="outline" onClick={onClose}> |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:25 | <div className="overflow-x-auto"> |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:29 | <th className="px-4 py-3 font-medium">Name</th> |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:30 | <th className="px-4 py-3 font-medium">Contact Person</th> |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:31 | <th className="px-4 py-3 font-medium">Phone</th> |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:32 | <th className="px-4 py-3 font-medium">Email</th> |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:33 | <th className="px-4 py-3 font-medium">Notes</th> |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:34 | <th className="px-4 py-3 font-medium">Status</th> |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:35 | <th className="px-4 py-3 text-right font-medium">Actions</th> |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:39 | {loading ? ( |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:47 | Loading suppliers... |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:57 | No suppliers have been added yet. |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:84 | aria-label={`Edit ${supplier.name}`} |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:85 | onClick={() => onEdit(supplier)} |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:92 | aria-label={`Archive ${supplier.name}`} |
| frontend/app/(app)/suppliers/_components/supplier-table.tsx:97 | onClick={() => onArchive(supplier)} |

Permission: Session guard in frontend/app/(app)/layout.tsx:27; no per-operation permission gate. API remains authority.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### /login - Authentication

Source: frontend/app/login/page.tsx:1. Email/password, submit; loading and error state.

API dependencies: POST /login, GET /me.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|
| frontend/app/login/page.tsx:23 | const [loading, setLoading] = useState(false) |
| frontend/app/login/page.tsx:28 | setLoading(true) |
| frontend/app/login/page.tsx:65 | setLoading(false) |
| frontend/app/login/page.tsx:80 | <form onSubmit={handleSubmit}> |
| frontend/app/login/page.tsx:88 | placeholder="you@example.com" |
| frontend/app/login/page.tsx:100 | placeholder="Password" |
| frontend/app/login/page.tsx:106 | {error ? ( |
| frontend/app/login/page.tsx:113 | {loading ? ( |

Permission: Public route.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

### / - Entry redirect

Source: frontend/app/page.tsx:1. No form; redirects to /login.

API dependencies: None.

| Evidence | Form/table/action/state/accessibility/layout source |
|---|---|

Permission: Public route.
Keyboard/responsive verification: native controls and responsive class evidence above; focus trapping, screen reader announcements, scanner behavior and actual small-screen usability require runtime review.

## Shared UI/navigation and gaps

- Navigation is a flat sidebar: Dashboard, Products, POS, Orders, Invoices, Returns, Reports, Inventory, Customers, Suppliers, Settings, Users, plus Platform Businesses for admin (frontend/components/ui/app-sidebar.tsx:35). It does not implement the planned Profile / Company Setup / Product Setup / Sales / Purchases / Stocks / Accounts / Expenses hierarchy. Settings/products/inventory are reusable starting points. Accounts, expenses, purchasing workflow and profile editing screens are absent.
- Balansa reference screenshots were not found. **Direct visual comparison was not performed.** The proposed 90% familiarity target cannot be verified from this repository.
- Shared Button/Input/Label/Card/Field/AlertDialog primitives, AppHeader/AppSidebar and QueryProvider are reusable. Domain form dialogs are custom overlays; focus trap, Escape dismissal and focus return are not consistently explicit. Native labels/buttons and focus-visible styles help but do not establish WCAG conformance.
- AppSidebar has fixed-width layout; no mobile collapse/navigation pattern was identified. Many tables have horizontal scroll and grids use breakpoints. Do not equate those classes with tested mobile usability.
- POS has +/- integer cart controls; backend accepts Decimal quantities. No direct fractional quantity editor/UOM selector. ProductPicker matches name/SKU, not barcode. No scanner handling or keyboard shortcuts.
- Most screens implement loading/empty/error UI; API wrappers frequently surface raw response.text() rather than field-level errors. Settings/admin/receipts use manual fetch state while other screens use React Query. Logout silently stays on screen on failure.
- Root metadata remains Create Next App (frontend/app/layout.tsx:17); user email is explicitly None in app/services/user_service.py:13. IDs appear as fallback display names. These are source-visible placeholders, not proof of mock operational data. AI eval numeric fixtures are test-like data, not connected reports.
- Client amount previews repeat backend calculations using JavaScript Number; backend Decimal per-line rounding is authoritative. Receipt/return previews also duplicate arithmetic. A future quotation/preview contract or shared documented rounding cases would reduce divergence.
- Currency helpers hardcode USD in products, POS, orders, returns and reports. Invoice/customer-profile/receipt views read business currency. Product default tax is initialized from settings in UI, while direct product API requires tax_rate.
- No standalone payment screen, role-permission management, user status update, stock-count workflow or product-supplier linking screen. /roles creation and product-supplier endpoints are backend-only foundations.
- Same module-scoped query keys survive account changes under root QueryProvider; logout never clears cache. See S01 before relying on shared-terminal privacy.
- All list-heavy operational pages should be tested with realistic volume. Most backend queries load all records; product picker renders all matching products without paging/virtualization.

## Complete component and API helper inventory


### frontend/components/query-provider.tsx

- 6: export function QueryProvider({ children }: { children: ReactNode }) {

### frontend/components/ui/app-header.tsx

- 8: export function AppHeader({
- 20: const response = await fetch(
- 23: method: "POST",

### frontend/components/ui/app-sidebar.tsx

- 19: export function AppSidebar({

### frontend/app/(app)/customers/_components/archive-customer-dialog.tsx

- 22: export function ArchiveCustomerDialog({

### frontend/app/(app)/customers/_components/customer-form-dialog.tsx

- 33: export function CustomerFormDialog({

### frontend/app/(app)/customers/_components/customer-search.tsx

- 12: export function CustomerSearch({

### frontend/app/(app)/customers/_components/customer-table.tsx

- 17: export function CustomerTable({

### frontend/app/(app)/customers/_lib/customer-api.ts

- 18: const response = await fetch(apiUrl(endpoint), {
- 35: export function customerToForm(customer: Customer): CustomerFormState {
- 59: export async function getCustomers(search: string) {
- 68: return fetchJson<Customer[]>(`/customers${query ? `?${query}` : ""}`)
- 71: export async function createCustomer(form: CustomerFormState) {
- 74: return fetchJson<Customer>("/customers", {
- 75: method: "POST",
- 80: export async function updateCustomer(customerId: string, form: CustomerFormState) {
- 81: return fetchJson<Customer>(`/customers/${customerId}`, {
- 82: method: "PATCH",
- 87: export async function archiveCustomer(customerId: string) {
- 88: return fetchJson<Customer>(`/customers/${customerId}/archive`, {
- 89: method: "PATCH",
- 93: export async function getCustomerProfile(customerId: string) {
- 94: return fetchJson<CustomerProfile>(`/customers/${customerId}/profile`)

### frontend/app/(app)/customers/_lib/customer-types.ts

- 1: export type Customer = {
- 12: export type CustomerFormState = {
- 22: export const emptyCustomerForm: CustomerFormState = {
- 32: export const customerStatusOptions = ["active", "inactive", "archived"]
- 33: export const customerTypeOptions = ["individual", "business"] as const
- 35: export type CustomerProfile = {
- 46: export type CustomerProfileOrder = {
- 54: payment_method: string / null
- 60: export type CustomerProfileReturn = {
- 68: refund_method: string / null

### frontend/app/(app)/inventory/_components/inventory-action-form.tsx

- 36: export function InventoryActionForm({

### frontend/app/(app)/inventory/_components/low-stock-list.tsx

- 15: export function LowStockList({

### frontend/app/(app)/inventory/_components/movement-history-table.tsx

- 34: export function MovementHistoryTable({

### frontend/app/(app)/inventory/_components/product-selector.tsx

- 16: export function ProductSelector({

### frontend/app/(app)/inventory/_lib/inventory-api.ts

- 21: const response = await fetch(apiUrl(endpoint), {
- 54: export function formatQuantity(value: string / number) {
- 66: export function formatDateTime(value: string) {
- 79: export async function getProducts() {
- 80: return fetchJson<Product[]>("/products")
- 83: export async function getLowStockProducts() {
- 84: return fetchJson<LowStockProduct[]>("/inventory/low-stock")
- 87: export async function getProductStock(productId: string) {
- 88: return fetchJson<StockSummary>(`/inventory/products/${productId}/stock`)
- 91: export async function getProductMovements(productId: string) {
- 97: export async function createInventoryMovement(
- 105: method: "POST",

### frontend/app/(app)/inventory/_lib/inventory-types.ts

- 1: export type Product = {
- 9: export type StockSummary = {
- 14: export type InventoryMovement = {
- 22: export type LowStockProduct = {
- 30: export type InventoryAction =
- 38: export type InventoryFormState = {
- 44: export const emptyInventoryForm: InventoryFormState = {

### frontend/app/(app)/inventory/receipts/_components/stock-receipt-detail-panel.tsx

- 20: export function StockReceiptDetailPanel({

### frontend/app/(app)/inventory/receipts/_components/stock-receipt-form.tsx

- 39: export function estimatedReceiptTotal(form: StockReceiptFormState) {
- 46: export function validateReceiptForm(form: StockReceiptFormState) {
- 86: export function StockReceiptForm({

### frontend/app/(app)/inventory/receipts/_components/stock-receipt-history-table.tsx

- 21: export function StockReceiptHistoryTable({

### frontend/app/(app)/inventory/receipts/_lib/stock-receipt-api.ts

- 20: const response = await fetch(apiUrl(endpoint), {
- 37: export function formatMoney(value: string / number, currency: string) {
- 50: export function formatQuantity(value: string / number) {
- 62: export function formatDate(value: string) {
- 74: export function formatDateTime(value: string) {
- 87: export async function getReceiptSuppliers() {
- 88: const suppliers = await fetchJson<SupplierOption[]>("/suppliers")
- 93: export async function getReceiptProducts() {
- 94: const products = await fetchJson<ProductOption[]>("/products")
- 99: export async function getStockReceipts() {
- 100: return fetchJson<StockReceiptListItem[]>("/inventory/receipts")
- 103: export async function getStockReceipt(receiptId: string) {
- 104: return fetchJson<StockReceiptDetail>(`/inventory/receipts/${receiptId}`)
- 107: export async function createStockReceipt(form: StockReceiptFormState) {
- 108: return fetchJson<StockReceiptDetail>("/inventory/receipts", {
- 109: method: "POST",

### frontend/app/(app)/inventory/receipts/_lib/stock-receipt-types.ts

- 1: export type SupplierOption = {
- 7: export type ProductOption = {
- 14: export type StockReceiptFormItem = {
- 20: export type StockReceiptFormState = {
- 28: export type StockReceiptListItem = {
- 39: export type StockReceiptDetailItem = {
- 49: export type StockReceiptDetail = {
- 70: export const emptyReceiptItem: StockReceiptFormItem = {
- 76: export function todayDate() {
- 80: export const emptyReceiptForm: StockReceiptFormState = {

### frontend/app/(app)/layout.tsx

- 13: export default function AppLayout({
- 27: const response = await fetch(

### frontend/app/(app)/orders/_components/order-detail-panel.tsx

- 22: export function OrderDetailPanel({

### frontend/app/(app)/orders/_components/orders-table.tsx

- 22: export function OrdersTable({

### frontend/app/(app)/orders/_lib/order-api.ts

- 19: const response = await fetch(apiUrl(endpoint), {
- 36: export function formatMoney(value: string / number) {
- 49: export function formatDateTime(value: string) {
- 62: export function shortOrderId(orderId: string) {
- 66: export async function getOrders() {
- 67: return fetchJson<OrderSummary[]>("/orders")
- 70: export async function getOrder(orderId: string) {
- 71: return fetchJson<OrderDetail>(`/orders/${orderId}`)
- 74: export async function getOrderProducts() {
- 75: return fetchJson<Product[]>("/products")
- 78: export async function getOrderCustomers() {
- 79: return fetchJson<Customer[]>("/customers")

### frontend/app/(app)/orders/_lib/order-types.ts

- 1: export type OrderSummary = {
- 14: export type OrderInvoice = {
- 20: export type OrderItem = {
- 30: export type OrderPayment = {
- 32: method: string
- 39: export type OrderDetail = OrderSummary & {
- 44: export type Product = {
- 50: export type Customer = {

### frontend/app/(app)/pos/_components/cart-panel.tsx

- 36: export function CartPanel({

### frontend/app/(app)/pos/_components/checkout-summary.tsx

- 12: export function CheckoutSummary({ result }: CheckoutSummaryProps) {

### frontend/app/(app)/pos/_components/product-picker.tsx

- 18: export function ProductPicker({

### frontend/app/(app)/pos/_lib/pos-api.ts

- 19: const response = await fetch(apiUrl(endpoint), {
- 36: export function toMoney(value: string / number) {
- 49: export function toNumber(value: string / number) {
- 55: export async function getPosProducts() {
- 56: return fetchJson<Product[]>("/products")
- 59: export async function getPosCustomers() {
- 60: return fetchJson<Customer[]>("/customers")
- 63: export async function checkout(payload: {
- 67: payment_method: PaymentMethod
- 70: return fetchJson<CheckoutResult>("/checkout", {
- 71: method: "POST",

### frontend/app/(app)/pos/_lib/pos-types.ts

- 1: export type Product = {
- 10: export type Customer = {
- 18: export type CartItem = {
- 23: export type PaymentMethod = "cash" / "card" / "other"
- 25: export type CheckoutResult = {
- 33: method: string

### frontend/app/(app)/products/_components/category-manager.tsx

- 19: export function CategoryManager({

### frontend/app/(app)/products/_components/product-filters.tsx

- 18: export function ProductFilters({

### frontend/app/(app)/products/_components/product-form-dialog.tsx

- 34: export function ProductFormDialog({

### frontend/app/(app)/products/_components/product-table.tsx

- 28: export function ProductTable({

### frontend/app/(app)/products/_lib/product-api.ts

- 18: const response = await fetch(apiUrl(endpoint), {
- 35: export function productToForm(product: Product): ProductFormState {
- 63: export function formatCurrency(value: string / number) {
- 76: export async function getCategories() {
- 77: return fetchJson<Category[]>("/categories")
- 80: export async function createCategory(name: string) {
- 81: return fetchJson<Category>("/categories", {
- 82: method: "POST",
- 87: export async function updateCategory(categoryId: string, name: string) {
- 88: return fetchJson<Category>(`/categories/${categoryId}`, {
- 89: method: "PATCH",
- 94: export async function archiveCategory(categoryId: string) {
- 95: return fetchJson<Category>(`/categories/${categoryId}/archive`, {
- 96: method: "PATCH",
- 100: export async function getProducts(filters: {
- 121: return fetchJson<Product[]>(`/products${query ? `?${query}` : ""}`)
- 124: export async function createProduct(form: ProductFormState) {
- 127: return fetchJson<Product>("/products", {
- 128: method: "POST",
- 133: export async function updateProduct(productId: string, form: ProductFormState) {
- 134: return fetchJson<Product>(`/products/${productId}`, {
- 135: method: "PATCH",
- 140: export async function archiveProduct(productId: string) {
- 141: return fetchJson<Product>(`/products/${productId}/archive`, {
- 142: method: "PATCH",

### frontend/app/(app)/products/_lib/product-types.ts

- 1: export type Product = {
- 14: export type Category = {
- 20: export type ProductFormState = {
- 32: export const emptyProductForm: ProductFormState = {
- 44: export const productStatusOptions = ["active", "inactive", "archived"]

### frontend/app/(app)/reports/_components/customers-section.tsx

- 11: export function CustomersSection({ report }: CustomersSectionProps) {

### frontend/app/(app)/reports/_components/date-range-filter.tsx

- 28: export function DateRangeFilter({ value, onChange }: DateRangeFilterProps) {

### frontend/app/(app)/reports/_components/inventory-section.tsx

- 21: export function InventorySection({ report }: InventorySectionProps) {

### frontend/app/(app)/reports/_components/kpi-grid.tsx

- 25: export function KpiGrid({ cards, loading = false }: KpiGridProps) {

### frontend/app/(app)/reports/_components/products-section.tsx

- 14: export function ProductsSection({ report }: ProductsSectionProps) {

### frontend/app/(app)/reports/_components/report-table.tsx

- 27: export function ReportTable<T>({

### frontend/app/(app)/reports/_components/returns-section.tsx

- 17: export function ReturnsSection({ report }: ReturnsSectionProps) {

### frontend/app/(app)/reports/_components/sales-section.tsx

- 16: export function SalesSection({ report }: SalesSectionProps) {

### frontend/app/(app)/reports/_lib/report-api.ts

- 36: const response = await fetch(apiUrl(endpoint), {
- 48: export function getDashboardReport(rangeState: DateRangeState) {
- 54: export function getSalesReport(rangeState: DateRangeState) {
- 55: return fetchJson<SalesReport>(`/reports/sales?${reportQuery(rangeState)}`)
- 58: export function getProductsReport(rangeState: DateRangeState) {
- 64: export function getCustomersReport(rangeState: DateRangeState) {
- 70: export function getReturnsReport(rangeState: DateRangeState) {
- 71: return fetchJson<ReturnsReport>(`/reports/returns?${reportQuery(rangeState)}`)
- 74: export function getInventoryReport() {
- 75: return fetchJson<InventoryReport>("/reports/inventory")
- 78: export function formatMoney(value: MoneyValue) {
- 91: export function formatQuantity(value: MoneyValue) {
- 103: export function formatDate(value: string) {
- 116: export function formatDateTime(value: string) {
- 129: export function shortId(id: string) {

### frontend/app/(app)/reports/_lib/report-types.ts

- 1: export type ReportRange =
- 10: export type MoneyValue = string / number
- 12: export type DateRangeState = {
- 18: export type DashboardReport = {
- 28: export type SalesReport = {
- 35: method: string
- 47: export type ProductsReport = {
- 69: export type CustomersReport = {
- 82: export type ReturnsReport = {
- 92: export type InventoryReport = {

### frontend/app/(app)/returns/_components/return-create-panel.tsx

- 38: onRefundMethodChange: (method: "cash" / "card" / "other") => void
- 43: export function ReturnCreatePanel({

### frontend/app/(app)/returns/_components/return-detail-panel.tsx

- 19: export function ReturnDetailPanel({

### frontend/app/(app)/returns/_components/returns-history-table.tsx

- 19: export function ReturnsHistoryTable({

### frontend/app/(app)/returns/_lib/return-api.ts

- 23: const response = await fetch(apiUrl(endpoint), {
- 40: export function toNumber(value: MoneyValue) {
- 46: export function formatMoney(value: MoneyValue / null) {
- 59: export function formatDateTime(value: string) {
- 72: export function shortId(id: string) {
- 76: export function getOrders() {
- 77: return fetchJson<OrderSummary[]>("/orders")
- 80: export function getOrder(orderId: string) {
- 81: return fetchJson<OrderDetail>(`/orders/${orderId}`)
- 84: export function getProducts() {
- 85: return fetchJson<Product[]>("/products")
- 88: export function getReturns() {
- 89: return fetchJson<ReturnSummary[]>("/returns")
- 92: export function getReturn(returnId: string) {
- 93: return fetchJson<ReturnDetail>(`/returns/${returnId}`)
- 96: export function createReturn(payload: ReturnPayload) {
- 97: return fetchJson<CreatedReturn>("/returns", {
- 98: method: "POST",

### frontend/app/(app)/returns/_lib/return-types.ts

- 1: export type MoneyValue = string / number
- 3: export type OrderInvoice = {
- 9: export type OrderSummary = {
- 18: export type OrderItem = {
- 28: export type OrderDetail = OrderSummary & {
- 35: export type Product = {
- 41: export type ReturnSummary = {
- 47: refund_method: string / null
- 52: export type ReturnDetail = {
- 64: method: string
- 92: export type CreatedReturn = Omit<ReturnDetail, "order" / "invoice">
- 94: export type ReturnFormItem = {
- 100: export type ReturnPayload = {
- 108: refund_method: "cash" / "card" / "other"

### frontend/app/(app)/settings/_lib/settings-api.ts

- 17: const response = await fetch(apiUrl(endpoint), {
- 34: export function settingsToForm(
- 52: export function settingsPayload(form: BusinessSettingsForm) {
- 68: export function getBusinessSettings() {
- 69: return fetchJson<BusinessSettings>("/business/settings")
- 72: export function updateBusinessSettings(form: BusinessSettingsForm) {
- 73: return fetchJson<BusinessSettings>("/business/settings", {
- 74: method: "PATCH",

### frontend/app/(app)/settings/_lib/settings-types.ts

- 1: export type BusinessSettings = {
- 16: export type BusinessSettingsForm = {
- 30: export const emptyBusinessSettingsForm: BusinessSettingsForm = {

### frontend/app/(app)/suppliers/_components/archive-supplier-dialog.tsx

- 22: export function ArchiveSupplierDialog({

### frontend/app/(app)/suppliers/_components/supplier-form-dialog.tsx

- 32: export function SupplierFormDialog({

### frontend/app/(app)/suppliers/_components/supplier-table.tsx

- 16: export function SupplierTable({

### frontend/app/(app)/suppliers/_lib/supplier-api.ts

- 17: const response = await fetch(apiUrl(endpoint), {
- 34: export function supplierToForm(supplier: Supplier): SupplierFormState {
- 58: export async function getSuppliers() {
- 59: return fetchJson<Supplier[]>("/suppliers")
- 62: export async function createSupplier(form: SupplierFormState) {
- 65: return fetchJson<Supplier>("/suppliers", {
- 66: method: "POST",
- 71: export async function updateSupplier(supplierId: string, form: SupplierFormState) {
- 72: return fetchJson<Supplier>(`/suppliers/${supplierId}`, {
- 73: method: "PATCH",
- 78: export async function archiveSupplier(supplierId: string) {
- 79: return fetchJson<Supplier>(`/suppliers/${supplierId}/archive`, {
- 80: method: "PATCH",

### frontend/app/(app)/suppliers/_lib/supplier-types.ts

- 1: export type Supplier = {
- 12: export type SupplierFormState = {
- 22: export const emptySupplierForm: SupplierFormState = {
- 32: export const supplierStatusOptions = ["active", "inactive", "archived"]

### frontend/app/layout.tsx

- 16: export const metadata: Metadata = {
- 21: export default function RootLayout({ children }: LayoutProps<"/">) {

## Duplication, disconnected code and reuse

API URL construction, credentials, response error parsing and currency formatting are repeated across domain helpers and inline pages. Retain domain boundaries but consolidate an authenticated transport/cache identity convention. money helpers repeat between order/return/receipt services. Generic receive and supplier receipt both add stock, with different traceability. Do not remove either until callers/migration policy are decided.

app/auth/permissions.py:10 is unused by routes. app/database/connection.py:28 test_connection has no /health consumer. app/services/ai/schemas.py:6 and evals/business_insights/cases.json:1 are untracked preparatory AI work; no AI router/UI/runner is wired. Preserve it as pre-existing work, defer feature readiness claims. No independent repository layer exists; direct service queries are intentional existing architecture, not evidence of an unused repository module.
