# Database and architecture audit

Audit: 2026-11-26. STATIC_REVIEW only. No migrations executed. Deployed schema, PostgreSQL server version, RLS, index state and data quality are UNVERIFIED.

## Architecture

Next.js App Router client screens call separate FastAPI JSON endpoints with HttpOnly cookies. Routers call service functions, which open synchronous SQLAlchemy SessionLocal sessions and query models directly. No repository abstraction exists. PostgreSQL UUID/NUMERIC and date aggregations are used. Supabase provides identity; local profiles supply tenant/role. Alembic imports model metadata. Evidence: app/main.py:20, app/database/connection.py:21, app/auth/dependencies.py:13, app/models/__init__.py:5, migrations/env.py:34.

Retain the modular monolith. A reusable unit-of-work/service boundary is a proportionate improvement; checkout, receiving and returns already concentrate orchestration.

## Precision, integrity and ownership

- Stock is derived from SUM(inventory_movements.quantity), not stored on product (app/services/inventory_service.py:139). Quantities are NUMERIC(14,3); threshold is integer. Decimal requests lack scale/max-digit limits, allowing calculations at precision beyond stored quantities (S06).
- Document monetary totals are stored; customer/report summaries derive from transactions. No AR/AP account balance ledger exists.
- Money is mainly NUMERIC(14,2); product prices, receipt unit costs and return unit prices use NUMERIC(12,2); tax rate NUMERIC(5,2). Future pricing paths must reconcile narrower return-price storage.
- Direct parents have business_id; child items inherit through document FKs. Product-supplier association inherits through both masters; role-permission through role; permissions are global. No composite FK enforces tenant equality across related rows.
- profiles.id corresponds to Supabase auth identity by application convention; no auth.users FK or sync migration exists.
- No CheckConstraint was found in models/migrations. Status, movement and payment methods are DB strings with only selected request enum validation. SKU/barcode/category/role names have no tenant uniqueness constraint.
- No ON DELETE CASCADE was found. Default FKs restrict referenced deletions; deployed constraints remain unverified. No transaction mutation/deletion API was found, but DB immutability and period locking are absent.
- Archive preserves master IDs. Monetary order-line values are frozen; invoices read current product/customer/business/currency values (app/services/invoice_service.py:133).
- Receipt movements have actual receipt/item FKs. Sale/return movements have text references only, with no unique source-posting key.
- Receipt costs are retained but do not update product.cost_price. Valuation is current stock x editable product cost, excluding archived products even if they retain stock (app/services/report_service.py:541). No FIFO, weighted average or COGS ledger.
- Reporting indexes exist; product name/SKU ILIKE search is unpaginated and lacks dedicated catalog/search indexes. Return-item FK indexes are absent. Benchmark a synthetic 3,000+ item catalog.
- ORM onupdate timestamps are not UPDATE triggers in migrations. Direct SQL updates need not update updated_at.

## Complete entity inventory

Every mapped column follows, including type, PK/FK, nullability, default, status, timestamps and actor. A missing field means it is absent. Column mapping expressions preserve precise type/constraint detail. Children have no independent archive lifecycle unless shown.

### businesses

Purpose: Tenant identity/settings. Ownership: Tenant root. Model: app/models/business.py:12.

Migration coverage: migrations/versions/35fcc01ada87_create_businesses_table.py:24; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:23; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:27; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:31; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:35; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:39; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:48; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:57; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:66; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:75; migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:83.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/business.py:15 |
| name | Mapped[str] = mapped_column(String(255), nullable=False) | app/models/business.py:21 |
| logo_url | Mapped[str / None] = mapped_column(String(500), nullable=True) | app/models/business.py:26 |
| address | Mapped[str / None] = mapped_column(String(500), nullable=True) | app/models/business.py:31 |
| phone | Mapped[str / None] = mapped_column(String(50), nullable=True) | app/models/business.py:36 |
| email | Mapped[str / None] = mapped_column(String(255), nullable=True) | app/models/business.py:41 |
| currency | Mapped[str] = mapped_column(String(3), nullable=False, default='USD', server_default='USD') | app/models/business.py:46 |
| default_tax_rate | Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal('0.00'), server_default='0') | app/models/business.py:53 |
| tax_label | Mapped[str] = mapped_column(String(50), nullable=False, default='Tax', server_default='Tax') | app/models/business.py:60 |
| invoice_prefix | Mapped[str] = mapped_column(String(20), nullable=False, default='INV', server_default='INV') | app/models/business.py:67 |
| invoice_business_name | Mapped[str / None] = mapped_column(String(255), nullable=True) | app/models/business.py:74 |
| invoice_business_details | Mapped[str / None] = mapped_column(Text, nullable=True) | app/models/business.py:79 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='active') | app/models/business.py:84 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/business.py:90 |
| updated_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()) | app/models/business.py:95 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: No outbound FK.
Lifecycle: status-based archive/inactivation in service APIs; no physical delete API.

### categories

Purpose: Flat classification. Ownership: Direct business_id. Model: app/models/category.py:11.

Migration coverage: migrations/versions/eb319a3376e6_create_categories_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/category.py:14 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/category.py:20 |
| name | Mapped[str] = mapped_column(String(100), nullable=False) | app/models/category.py:26 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='active') | app/models/category.py:31 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/category.py:37 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: business_id -> businesses.id.
Lifecycle: status-based archive/inactivation in service APIs; no physical delete API.

### customers

Purpose: Customer master/CRM. Ownership: Direct business_id. Model: app/models/customer.py:11.

Migration coverage: migrations/versions/6b9d2f4a8c1e_add_customer_crm_fields.py:23; migrations/versions/6b9d2f4a8c1e_add_customer_crm_fields.py:32; migrations/versions/be2296dfd360_create_customers_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/customer.py:14 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/customer.py:20 |
| name | Mapped[str] = mapped_column(String(150), nullable=False) | app/models/customer.py:26 |
| phone | Mapped[str / None] = mapped_column(String(50), nullable=True) | app/models/customer.py:31 |
| email | Mapped[str / None] = mapped_column(String(255), nullable=True) | app/models/customer.py:36 |
| address | Mapped[str / None] = mapped_column(String(500), nullable=True) | app/models/customer.py:41 |
| customer_type | Mapped[str] = mapped_column(String(50), nullable=False, default='individual', server_default='individual') | app/models/customer.py:46 |
| notes | Mapped[str / None] = mapped_column(Text, nullable=True) | app/models/customer.py:53 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='active') | app/models/customer.py:58 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False) | app/models/customer.py:64 |
| updated_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False) | app/models/customer.py:70 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: business_id -> businesses.id.
Lifecycle: status-based archive/inactivation in service APIs; no physical delete API.

### inventory_movements

Purpose: Signed quantity ledger. Ownership: Direct business_id. Model: app/models/inventory_movement.py:12.

Migration coverage: migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:96; migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:100; migrations/versions/de64c4972483_create_inventory_movements_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/inventory_movement.py:30 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/inventory_movement.py:36 |
| product_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('products.id'), nullable=False) | app/models/inventory_movement.py:42 |
| movement_type | Mapped[str] = mapped_column(String(50), nullable=False) | app/models/inventory_movement.py:48 |
| quantity | Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False) | app/models/inventory_movement.py:53 |
| reference | Mapped[str / None] = mapped_column(String(255), nullable=True) | app/models/inventory_movement.py:58 |
| notes | Mapped[str / None] = mapped_column(Text, nullable=True) | app/models/inventory_movement.py:63 |
| stock_receipt_id | Mapped[uuid.UUID / None] = mapped_column(UUID(as_uuid=True), ForeignKey('stock_receipts.id'), nullable=True) | app/models/inventory_movement.py:68 |
| stock_receipt_item_id | Mapped[uuid.UUID / None] = mapped_column(UUID(as_uuid=True), ForeignKey('stock_receipt_items.id'), nullable=True) | app/models/inventory_movement.py:74 |
| created_by | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('profiles.id'), nullable=False) | app/models/inventory_movement.py:80 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/inventory_movement.py:86 |

Table constraints/indexes: (Index('ix_inventory_movements_business_product', 'business_id', 'product_id'), Index('ix_inventory_movements_stock_receipt_id', 'stock_receipt_id'), Index('ix_inventory_movements_stock_receipt_item_id', 'stock_receipt_item_id')) (app/models/inventory_movement.py:14).
Related entities: business_id -> businesses.id; product_id -> products.id; stock_receipt_id -> stock_receipts.id; stock_receipt_item_id -> stock_receipt_items.id; created_by -> profiles.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### invoices

Purpose: Invoice number/order link. Ownership: Direct business_id. Model: app/models/invoice.py:11.

Migration coverage: migrations/versions/29373674663a_create_invoices_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/invoice.py:21 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/invoice.py:27 |
| order_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('orders.id'), nullable=False, unique=True) | app/models/invoice.py:33 |
| invoice_number | Mapped[str] = mapped_column(String(50), nullable=False) | app/models/invoice.py:40 |
| invoice_date | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False) | app/models/invoice.py:45 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False) | app/models/invoice.py:51 |

Table constraints/indexes: (UniqueConstraint('business_id', 'invoice_number', name='uq_invoices_business_id_invoice_number'),) (app/models/invoice.py:13).
Related entities: business_id -> businesses.id; order_id -> orders.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### orders

Purpose: Completed sale header. Ownership: Direct business_id. Model: app/models/order.py:12.

Migration coverage: migrations/versions/083cd56b0791_create_orders_order_items_and_payments.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/order.py:30 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/order.py:36 |
| customer_id | Mapped[uuid.UUID / None] = mapped_column(UUID(as_uuid=True), ForeignKey('customers.id'), nullable=True) | app/models/order.py:42 |
| subtotal | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/order.py:48 |
| discount_amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal('0.00')) | app/models/order.py:53 |
| tax_amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal('0.00')) | app/models/order.py:59 |
| total_amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/order.py:65 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='completed') | app/models/order.py:70 |
| created_by | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('profiles.id'), nullable=False) | app/models/order.py:76 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False) | app/models/order.py:82 |

Table constraints/indexes: (Index('ix_orders_business_status_created_at', 'business_id', 'status', 'created_at'), Index('ix_orders_business_customer_status_created_at', 'business_id', 'customer_id', 'status', 'created_at')) (app/models/order.py:14).
Related entities: business_id -> businesses.id; customer_id -> customers.id; created_by -> profiles.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### order_items

Purpose: Sale quantity/amount snapshots. Ownership: Inherited from parent/association; no own business_id. Model: app/models/order_item.py:11.

Migration coverage: migrations/versions/083cd56b0791_create_orders_order_items_and_payments.py:40.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/order_item.py:18 |
| order_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('orders.id'), nullable=False) | app/models/order_item.py:24 |
| product_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('products.id'), nullable=False) | app/models/order_item.py:30 |
| quantity | Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False) | app/models/order_item.py:36 |
| unit_price | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/order_item.py:41 |
| discount_amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal('0.00')) | app/models/order_item.py:46 |
| tax_amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal('0.00')) | app/models/order_item.py:52 |
| line_total | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/order_item.py:58 |

Table constraints/indexes: (Index('ix_order_items_order_id', 'order_id'), Index('ix_order_items_product_id', 'product_id')) (app/models/order_item.py:13).
Related entities: order_id -> orders.id; product_id -> products.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### payments

Purpose: Sale payment event. Ownership: Direct business_id. Model: app/models/payment.py:12.

Migration coverage: migrations/versions/083cd56b0791_create_orders_order_items_and_payments.py:53.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/payment.py:23 |
| order_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('orders.id'), nullable=False) | app/models/payment.py:29 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/payment.py:35 |
| method | Mapped[str] = mapped_column(String(50), nullable=False) | app/models/payment.py:41 |
| amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/payment.py:46 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='completed') | app/models/payment.py:51 |
| reference | Mapped[str / None] = mapped_column(String(255), nullable=True) | app/models/payment.py:57 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False) | app/models/payment.py:62 |

Table constraints/indexes: (Index('ix_payments_business_status_created_at', 'business_id', 'status', 'created_at'),) (app/models/payment.py:14).
Related entities: order_id -> orders.id; business_id -> businesses.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### permissions

Purpose: Global permission catalog. Ownership: Global. Model: app/models/permission.py:11.

Migration coverage: migrations/versions/fb91f12405b8_create_permissions_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/permission.py:14 |
| name | Mapped[str] = mapped_column(String(100), nullable=False, unique=True) | app/models/permission.py:20 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/permission.py:26 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: No outbound FK.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### products

Purpose: Catalog/pricing master. Ownership: Direct business_id. Model: app/models/product.py:12.

Migration coverage: migrations/versions/9c3f223fee30_create_products_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/product.py:15 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/product.py:21 |
| category_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('categories.id'), nullable=False) | app/models/product.py:27 |
| name | Mapped[str] = mapped_column(String(255), nullable=False) | app/models/product.py:33 |
| sku | Mapped[str] = mapped_column(String(100), nullable=False) | app/models/product.py:38 |
| barcode | Mapped[str] = mapped_column(String(100), nullable=False) | app/models/product.py:43 |
| cost_price | Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False) | app/models/product.py:48 |
| selling_price | Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False) | app/models/product.py:53 |
| tax_rate | Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False) | app/models/product.py:58 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='active') | app/models/product.py:63 |
| low_stock_threshold | Mapped[int] = mapped_column(nullable=False, default=0) | app/models/product.py:69 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/product.py:74 |
| updated_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()) | app/models/product.py:79 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: business_id -> businesses.id; category_id -> categories.id.
Lifecycle: status-based archive/inactivation in service APIs; no physical delete API.

### product_suppliers

Purpose: Product/supplier association. Ownership: Inherited from parent/association; no own business_id. Model: app/models/product_supplier.py:10.

Migration coverage: migrations/versions/0c7ef563f071_create_product_suppliers_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| product_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('products.id'), primary_key=True) | app/models/product_supplier.py:13 |
| supplier_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('suppliers.id'), primary_key=True) | app/models/product_supplier.py:19 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: product_id -> products.id; supplier_id -> suppliers.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### profiles

Purpose: Identity/business role. Ownership: Direct business_id. Model: app/models/profile.py:11.

Migration coverage: migrations/versions/8f1e2d3c4b5a_add_platform_admin_flag.py:23; migrations/versions/bd84310eafab_create_profiles_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True) | app/models/profile.py:21 |
| name | Mapped[str] = mapped_column(String(255), nullable=False) | app/models/profile.py:26 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/profile.py:31 |
| role_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('roles.id'), nullable=False) | app/models/profile.py:37 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='active') | app/models/profile.py:43 |
| is_platform_admin | Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default='false') | app/models/profile.py:49 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/profile.py:56 |

Table constraints/indexes: (Index('ix_profiles_business_status', 'business_id', 'status'),) (app/models/profile.py:13).
Related entities: business_id -> businesses.id; role_id -> roles.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### refunds

Purpose: One refund per return. Ownership: Direct business_id. Model: app/models/refund.py:12.

Migration coverage: migrations/versions/d2b114100ef4_create_returns_refunds_tables.py:41.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/refund.py:23 |
| return_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('returns.id'), nullable=False, unique=True) | app/models/refund.py:29 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/refund.py:36 |
| order_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('orders.id'), nullable=False) | app/models/refund.py:42 |
| method | Mapped[str] = mapped_column(String(50), nullable=False) | app/models/refund.py:48 |
| amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/refund.py:53 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='completed') | app/models/refund.py:58 |
| reference | Mapped[str / None] = mapped_column(String(255), nullable=True) | app/models/refund.py:64 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False) | app/models/refund.py:69 |

Table constraints/indexes: (Index('ix_refunds_business_status_created_at', 'business_id', 'status', 'created_at'),) (app/models/refund.py:14).
Related entities: return_id -> returns.id; business_id -> businesses.id; order_id -> orders.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### returns

Purpose: Sale return header. Ownership: Direct business_id. Model: app/models/return.py:21.

Migration coverage: migrations/versions/d2b114100ef4_create_returns_refunds_tables.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/return.py:32 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/return.py:38 |
| order_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('orders.id'), nullable=False) | app/models/return.py:44 |
| customer_id | Mapped[uuid.UUID / None] = mapped_column(UUID(as_uuid=True), ForeignKey('customers.id'), nullable=True) | app/models/return.py:50 |
| reason | Mapped[str] = mapped_column(Text, nullable=False) | app/models/return.py:56 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='completed') | app/models/return.py:61 |
| restock | Mapped[bool] = mapped_column(Boolean, nullable=False) | app/models/return.py:67 |
| total_refund_amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/return.py:72 |
| created_by | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('profiles.id'), nullable=False) | app/models/return.py:77 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False) | app/models/return.py:83 |

Table constraints/indexes: (Index('ix_returns_business_status_created_at', 'business_id', 'status', 'created_at'),) (app/models/return.py:23).
Related entities: business_id -> businesses.id; order_id -> orders.id; customer_id -> customers.id; created_by -> profiles.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### return_items

Purpose: Returned item and allocated amounts. Ownership: Inherited from parent/association; no own business_id. Model: app/models/return_item.py:11.

Migration coverage: migrations/versions/d2b114100ef4_create_returns_refunds_tables.py:57.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/return_item.py:14 |
| return_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('returns.id'), nullable=False) | app/models/return_item.py:20 |
| order_item_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('order_items.id'), nullable=False) | app/models/return_item.py:26 |
| product_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('products.id'), nullable=False) | app/models/return_item.py:32 |
| quantity | Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False) | app/models/return_item.py:38 |
| unit_price | Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False) | app/models/return_item.py:43 |
| discount_amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/return_item.py:48 |
| tax_amount | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/return_item.py:53 |
| line_total | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/return_item.py:58 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: return_id -> returns.id; order_item_id -> order_items.id; product_id -> products.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### roles

Purpose: Business roles. Ownership: Direct business_id. Model: app/models/role.py:11.

Migration coverage: migrations/versions/56526c874814_create_roles_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/role.py:14 |
| name | Mapped[str] = mapped_column(String(100), nullable=False) | app/models/role.py:20 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/role.py:25 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/role.py:31 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: business_id -> businesses.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### role_permissions

Purpose: Role permission membership. Ownership: Inherited from parent/association; no own business_id. Model: app/models/role_permission.py:10.

Migration coverage: migrations/versions/aad02c7be80b_create_role_permissions_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| role_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('roles.id'), primary_key=True) | app/models/role_permission.py:13 |
| permission_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('permissions.id'), primary_key=True) | app/models/role_permission.py:19 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: role_id -> roles.id; permission_id -> permissions.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### stock_receipts

Purpose: Supplier receipt header. Ownership: Direct business_id. Model: app/models/stock_receipt.py:12.

Migration coverage: migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:23.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/stock_receipt.py:27 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/stock_receipt.py:33 |
| supplier_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('suppliers.id'), nullable=False) | app/models/stock_receipt.py:39 |
| receipt_date | Mapped[date] = mapped_column(Date, nullable=False) | app/models/stock_receipt.py:45 |
| reference | Mapped[str / None] = mapped_column(String(255), nullable=True) | app/models/stock_receipt.py:50 |
| notes | Mapped[str / None] = mapped_column(Text, nullable=True) | app/models/stock_receipt.py:55 |
| total_cost | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/stock_receipt.py:60 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='completed', server_default='completed') | app/models/stock_receipt.py:65 |
| created_by | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('profiles.id'), nullable=False) | app/models/stock_receipt.py:72 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/stock_receipt.py:78 |
| updated_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()) | app/models/stock_receipt.py:83 |

Table constraints/indexes: (Index('ix_stock_receipts_business_receipt_date', 'business_id', 'receipt_date'), Index('ix_stock_receipts_business_supplier', 'business_id', 'supplier_id')) (app/models/stock_receipt.py:14).
Related entities: business_id -> businesses.id; supplier_id -> suppliers.id; created_by -> profiles.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### stock_receipt_items

Purpose: Received quantities/costs. Ownership: Inherited from parent/association; no own business_id. Model: app/models/stock_receipt_item.py:12.

Migration coverage: migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:67.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/stock_receipt_item.py:25 |
| stock_receipt_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('stock_receipts.id'), nullable=False) | app/models/stock_receipt_item.py:31 |
| product_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('products.id'), nullable=False) | app/models/stock_receipt_item.py:37 |
| quantity | Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False) | app/models/stock_receipt_item.py:43 |
| unit_cost | Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False) | app/models/stock_receipt_item.py:48 |
| line_total | Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False) | app/models/stock_receipt_item.py:53 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/stock_receipt_item.py:58 |

Table constraints/indexes: (Index('ix_stock_receipt_items_stock_receipt_id', 'stock_receipt_id'), Index('ix_stock_receipt_items_product_id', 'product_id')) (app/models/stock_receipt_item.py:14).
Related entities: stock_receipt_id -> stock_receipts.id; product_id -> products.id.
Lifecycle: No archive API; status, where present, describes lifecycle. No deleted_at.

### suppliers

Purpose: Supplier contact master. Ownership: Direct business_id. Model: app/models/supplier.py:11.

Migration coverage: migrations/versions/7c3a1d9e5b2f_add_supplier_notes.py:23; migrations/versions/fd9b38e87b44_create_suppliers_table.py:24.

| Column | Mapping / constraints / defaults | Source |
|---|---|---|
| id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) | app/models/supplier.py:14 |
| business_id | Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('businesses.id'), nullable=False) | app/models/supplier.py:20 |
| name | Mapped[str] = mapped_column(String(255), nullable=False) | app/models/supplier.py:26 |
| contact_person | Mapped[str] = mapped_column(String(255), nullable=False) | app/models/supplier.py:31 |
| phone | Mapped[str] = mapped_column(String(50), nullable=False) | app/models/supplier.py:36 |
| email | Mapped[str] = mapped_column(String(255), nullable=False) | app/models/supplier.py:41 |
| address | Mapped[str] = mapped_column(String(500), nullable=False) | app/models/supplier.py:46 |
| notes | Mapped[str / None] = mapped_column(Text, nullable=True) | app/models/supplier.py:51 |
| status | Mapped[str] = mapped_column(String(50), nullable=False, default='active') | app/models/supplier.py:56 |
| created_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now()) | app/models/supplier.py:62 |
| updated_at | Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()) | app/models/supplier.py:67 |

Table constraints/indexes: None beyond column PK/FK/unique flags above.
Related entities: business_id -> businesses.id.
Lifecycle: status-based archive/inactivation in service APIs; no physical delete API.

## Entity relationships

Repository-defined FKs; optional and one-to-one cardinalities simplified to parent/child. No invented account entities.

```mermaid
erDiagram
    businesses ||--o{ categories : "business_id"
    businesses ||--o{ customers : "business_id"
    businesses ||--o{ inventory_movements : "business_id"
    products ||--o{ inventory_movements : "product_id"
    stock_receipts ||--o{ inventory_movements : "stock_receipt_id"
    stock_receipt_items ||--o{ inventory_movements : "stock_receipt_item_id"
    profiles ||--o{ inventory_movements : "created_by"
    businesses ||--o{ invoices : "business_id"
    orders ||--o{ invoices : "order_id"
    businesses ||--o{ orders : "business_id"
    customers ||--o{ orders : "customer_id"
    profiles ||--o{ orders : "created_by"
    orders ||--o{ order_items : "order_id"
    products ||--o{ order_items : "product_id"
    orders ||--o{ payments : "order_id"
    businesses ||--o{ payments : "business_id"
    businesses ||--o{ products : "business_id"
    categories ||--o{ products : "category_id"
    products ||--o{ product_suppliers : "product_id"
    suppliers ||--o{ product_suppliers : "supplier_id"
    businesses ||--o{ profiles : "business_id"
    roles ||--o{ profiles : "role_id"
    returns ||--o{ refunds : "return_id"
    businesses ||--o{ refunds : "business_id"
    orders ||--o{ refunds : "order_id"
    businesses ||--o{ returns : "business_id"
    orders ||--o{ returns : "order_id"
    customers ||--o{ returns : "customer_id"
    profiles ||--o{ returns : "created_by"
    returns ||--o{ return_items : "return_id"
    order_items ||--o{ return_items : "order_item_id"
    products ||--o{ return_items : "product_id"
    businesses ||--o{ roles : "business_id"
    roles ||--o{ role_permissions : "role_id"
    permissions ||--o{ role_permissions : "permission_id"
    businesses ||--o{ stock_receipts : "business_id"
    suppliers ||--o{ stock_receipts : "supplier_id"
    profiles ||--o{ stock_receipts : "created_by"
    stock_receipts ||--o{ stock_receipt_items : "stock_receipt_id"
    products ||--o{ stock_receipt_items : "product_id"
    businesses ||--o{ suppliers : "business_id"
```

## Migration history

Source graph, not deployed alembic_version. Upgrade operations shown; downgrade functions drop data.

Heads: 8f1e2d3c4b5a. Revisions: 20.


### 35fcc01ada87 <- None

migrations/versions/35fcc01ada87_create_businesses_table.py:1

- migrations/versions/35fcc01ada87_create_businesses_table.py:24: op.create_table('businesses', sa.Column('id', sa.UUID(), nullable=False), sa.Column('name', sa.String(), nullable=False), sa.Column('status', sa.String(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.PrimaryKeyConstraint('id'))

### 56526c874814 <- 35fcc01ada87

migrations/versions/56526c874814_create_roles_table.py:1

- migrations/versions/56526c874814_create_roles_table.py:24: op.create_table('roles', sa.Column('id', sa.UUID(), nullable=False), sa.Column('name', sa.String(length=100), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.PrimaryKeyConstraint('id'))

### bd84310eafab <- 56526c874814

migrations/versions/bd84310eafab_create_profiles_table.py:1

- migrations/versions/bd84310eafab_create_profiles_table.py:24: op.create_table('profiles', sa.Column('id', sa.UUID(), nullable=False), sa.Column('name', sa.String(length=255), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('role_id', sa.UUID(), nullable=False), sa.Column('status', sa.String(length=50), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.ForeignKeyConstraint(['role_id'], ['roles.id']), sa.PrimaryKeyConstraint('id'))

### fb91f12405b8 <- bd84310eafab

migrations/versions/fb91f12405b8_create_permissions_table.py:1

- migrations/versions/fb91f12405b8_create_permissions_table.py:24: op.create_table('permissions', sa.Column('id', sa.UUID(), nullable=False), sa.Column('name', sa.String(length=100), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('name'))

### aad02c7be80b <- fb91f12405b8

migrations/versions/aad02c7be80b_create_role_permissions_table.py:1

- migrations/versions/aad02c7be80b_create_role_permissions_table.py:24: op.create_table('role_permissions', sa.Column('role_id', sa.UUID(), nullable=False), sa.Column('permission_id', sa.UUID(), nullable=False), sa.ForeignKeyConstraint(['permission_id'], ['permissions.id']), sa.ForeignKeyConstraint(['role_id'], ['roles.id']), sa.PrimaryKeyConstraint('role_id', 'permission_id'))

### eb319a3376e6 <- aad02c7be80b

migrations/versions/eb319a3376e6_create_categories_table.py:1

- migrations/versions/eb319a3376e6_create_categories_table.py:24: op.create_table('categories', sa.Column('id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('name', sa.String(length=100), nullable=False), sa.Column('status', sa.String(length=50), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.PrimaryKeyConstraint('id'))

### 9c3f223fee30 <- eb319a3376e6

migrations/versions/9c3f223fee30_create_products_table.py:1

- migrations/versions/9c3f223fee30_create_products_table.py:24: op.create_table('products', sa.Column('id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('category_id', sa.UUID(), nullable=False), sa.Column('name', sa.String(length=255), nullable=False), sa.Column('sku', sa.String(length=100), nullable=False), sa.Column('barcode', sa.String(length=100), nullable=False), sa.Column('cost_price', sa.Numeric(precision=12, scale=2), nullable=False), sa.Column('selling_price', sa.Numeric(precision=12, scale=2), nullable=False), sa.Column('tax_rate', sa.Numeric(precision=5, scale=2), nullable=False), sa.Column('status', sa.String(length=50), nullable=False), sa.Column('low_stock_threshold', sa.Integer(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.ForeignKeyConstraint(['category_id'], ['categories.id']), sa.PrimaryKeyConstraint('id'))

### fd9b38e87b44 <- 9c3f223fee30

migrations/versions/fd9b38e87b44_create_suppliers_table.py:1

- migrations/versions/fd9b38e87b44_create_suppliers_table.py:24: op.create_table('suppliers', sa.Column('id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('name', sa.String(length=255), nullable=False), sa.Column('contact_person', sa.String(length=255), nullable=False), sa.Column('phone', sa.String(length=50), nullable=False), sa.Column('email', sa.String(length=255), nullable=False), sa.Column('address', sa.String(length=500), nullable=False), sa.Column('status', sa.String(length=50), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.PrimaryKeyConstraint('id'))

### 0c7ef563f071 <- fd9b38e87b44

migrations/versions/0c7ef563f071_create_product_suppliers_table.py:1

- migrations/versions/0c7ef563f071_create_product_suppliers_table.py:24: op.create_table('product_suppliers', sa.Column('product_id', sa.UUID(), nullable=False), sa.Column('supplier_id', sa.UUID(), nullable=False), sa.ForeignKeyConstraint(['product_id'], ['products.id']), sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id']), sa.PrimaryKeyConstraint('product_id', 'supplier_id'))

### de64c4972483 <- 0c7ef563f071

migrations/versions/de64c4972483_create_inventory_movements_table.py:1

- migrations/versions/de64c4972483_create_inventory_movements_table.py:24: op.create_table('inventory_movements', sa.Column('id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('product_id', sa.UUID(), nullable=False), sa.Column('movement_type', sa.String(length=50), nullable=False), sa.Column('quantity', sa.Numeric(precision=14, scale=3), nullable=False), sa.Column('reference', sa.String(length=255), nullable=True), sa.Column('notes', sa.Text(), nullable=True), sa.Column('created_by', sa.UUID(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.ForeignKeyConstraint(['created_by'], ['profiles.id']), sa.ForeignKeyConstraint(['product_id'], ['products.id']), sa.PrimaryKeyConstraint('id'))

### be2296dfd360 <- de64c4972483

migrations/versions/be2296dfd360_create_customers_table.py:1

- migrations/versions/be2296dfd360_create_customers_table.py:24: op.create_table('customers', sa.Column('id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('name', sa.String(length=150), nullable=False), sa.Column('phone', sa.String(length=50), nullable=True), sa.Column('email', sa.String(length=255), nullable=True), sa.Column('address', sa.String(length=500), nullable=True), sa.Column('status', sa.String(length=50), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.PrimaryKeyConstraint('id'))

### 083cd56b0791 <- be2296dfd360

migrations/versions/083cd56b0791_create_orders_order_items_and_payments.py:1

- migrations/versions/083cd56b0791_create_orders_order_items_and_payments.py:24: op.create_table('orders', sa.Column('id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('customer_id', sa.UUID(), nullable=True), sa.Column('subtotal', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('discount_amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('tax_amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('total_amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('status', sa.String(length=50), nullable=False), sa.Column('created_by', sa.UUID(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.ForeignKeyConstraint(['created_by'], ['profiles.id']), sa.ForeignKeyConstraint(['customer_id'], ['customers.id']), sa.PrimaryKeyConstraint('id'))
- migrations/versions/083cd56b0791_create_orders_order_items_and_payments.py:40: op.create_table('order_items', sa.Column('id', sa.UUID(), nullable=False), sa.Column('order_id', sa.UUID(), nullable=False), sa.Column('product_id', sa.UUID(), nullable=False), sa.Column('quantity', sa.Numeric(precision=14, scale=3), nullable=False), sa.Column('unit_price', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('discount_amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('tax_amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('line_total', sa.Numeric(precision=14, scale=2), nullable=False), sa.ForeignKeyConstraint(['order_id'], ['orders.id']), sa.ForeignKeyConstraint(['product_id'], ['products.id']), sa.PrimaryKeyConstraint('id'))
- migrations/versions/083cd56b0791_create_orders_order_items_and_payments.py:53: op.create_table('payments', sa.Column('id', sa.UUID(), nullable=False), sa.Column('order_id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('method', sa.String(length=50), nullable=False), sa.Column('amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('status', sa.String(length=50), nullable=False), sa.Column('reference', sa.String(length=255), nullable=True), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.ForeignKeyConstraint(['order_id'], ['orders.id']), sa.PrimaryKeyConstraint('id'))

### 29373674663a <- 083cd56b0791

migrations/versions/29373674663a_create_invoices_table.py:1

- migrations/versions/29373674663a_create_invoices_table.py:24: op.create_table('invoices', sa.Column('id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('order_id', sa.UUID(), nullable=False), sa.Column('invoice_number', sa.String(length=50), nullable=False), sa.Column('invoice_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.ForeignKeyConstraint(['order_id'], ['orders.id']), sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('business_id', 'invoice_number', name='uq_invoices_business_id_invoice_number'), sa.UniqueConstraint('order_id'))

### d2b114100ef4 <- 29373674663a

migrations/versions/d2b114100ef4_create_returns_refunds_tables.py:1

- migrations/versions/d2b114100ef4_create_returns_refunds_tables.py:24: op.create_table('returns', sa.Column('id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('order_id', sa.UUID(), nullable=False), sa.Column('customer_id', sa.UUID(), nullable=True), sa.Column('reason', sa.Text(), nullable=False), sa.Column('status', sa.String(length=50), nullable=False), sa.Column('restock', sa.Boolean(), nullable=False), sa.Column('total_refund_amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('created_by', sa.UUID(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.ForeignKeyConstraint(['created_by'], ['profiles.id']), sa.ForeignKeyConstraint(['customer_id'], ['customers.id']), sa.ForeignKeyConstraint(['order_id'], ['orders.id']), sa.PrimaryKeyConstraint('id'))
- migrations/versions/d2b114100ef4_create_returns_refunds_tables.py:41: op.create_table('refunds', sa.Column('id', sa.UUID(), nullable=False), sa.Column('return_id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('order_id', sa.UUID(), nullable=False), sa.Column('method', sa.String(length=50), nullable=False), sa.Column('amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('status', sa.String(length=50), nullable=False), sa.Column('reference', sa.String(length=255), nullable=True), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.ForeignKeyConstraint(['order_id'], ['orders.id']), sa.ForeignKeyConstraint(['return_id'], ['returns.id']), sa.PrimaryKeyConstraint('id'), sa.UniqueConstraint('return_id'))
- migrations/versions/d2b114100ef4_create_returns_refunds_tables.py:57: op.create_table('return_items', sa.Column('id', sa.UUID(), nullable=False), sa.Column('return_id', sa.UUID(), nullable=False), sa.Column('order_item_id', sa.UUID(), nullable=False), sa.Column('product_id', sa.UUID(), nullable=False), sa.Column('quantity', sa.Numeric(precision=14, scale=3), nullable=False), sa.Column('unit_price', sa.Numeric(precision=12, scale=2), nullable=False), sa.Column('discount_amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('tax_amount', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('line_total', sa.Numeric(precision=14, scale=2), nullable=False), sa.ForeignKeyConstraint(['order_item_id'], ['order_items.id']), sa.ForeignKeyConstraint(['product_id'], ['products.id']), sa.ForeignKeyConstraint(['return_id'], ['returns.id']), sa.PrimaryKeyConstraint('id'))

### 1d4e9b7c2a6f <- d2b114100ef4

migrations/versions/1d4e9b7c2a6f_add_reporting_indexes.py:1

- migrations/versions/1d4e9b7c2a6f_add_reporting_indexes.py:22: op.create_index('ix_orders_business_status_created_at', 'orders', ['business_id', 'status', 'created_at'])
- migrations/versions/1d4e9b7c2a6f_add_reporting_indexes.py:27: op.create_index('ix_payments_business_status_created_at', 'payments', ['business_id', 'status', 'created_at'])
- migrations/versions/1d4e9b7c2a6f_add_reporting_indexes.py:32: op.create_index('ix_refunds_business_status_created_at', 'refunds', ['business_id', 'status', 'created_at'])
- migrations/versions/1d4e9b7c2a6f_add_reporting_indexes.py:37: op.create_index('ix_returns_business_status_created_at', 'returns', ['business_id', 'status', 'created_at'])
- migrations/versions/1d4e9b7c2a6f_add_reporting_indexes.py:42: op.create_index('ix_inventory_movements_business_product', 'inventory_movements', ['business_id', 'product_id'])
- migrations/versions/1d4e9b7c2a6f_add_reporting_indexes.py:47: op.create_index('ix_order_items_order_id', 'order_items', ['order_id'])
- migrations/versions/1d4e9b7c2a6f_add_reporting_indexes.py:52: op.create_index('ix_order_items_product_id', 'order_items', ['product_id'])

### 8c2f9a6d1e7b <- 1d4e9b7c2a6f

migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:1

- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:23: op.add_column('businesses', sa.Column('logo_url', sa.String(length=500), nullable=True))
- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:27: op.add_column('businesses', sa.Column('address', sa.String(length=500), nullable=True))
- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:31: op.add_column('businesses', sa.Column('phone', sa.String(length=50), nullable=True))
- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:35: op.add_column('businesses', sa.Column('email', sa.String(length=255), nullable=True))
- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:39: op.add_column('businesses', sa.Column('currency', sa.String(length=3), server_default='USD', nullable=False))
- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:48: op.add_column('businesses', sa.Column('default_tax_rate', sa.Numeric(precision=5, scale=2), server_default='0', nullable=False))
- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:57: op.add_column('businesses', sa.Column('tax_label', sa.String(length=50), server_default='Tax', nullable=False))
- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:66: op.add_column('businesses', sa.Column('invoice_prefix', sa.String(length=20), server_default='INV', nullable=False))
- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:75: op.add_column('businesses', sa.Column('invoice_business_name', sa.String(length=255), nullable=True))
- migrations/versions/8c2f9a6d1e7b_add_business_settings_fields.py:83: op.add_column('businesses', sa.Column('invoice_business_details', sa.Text(), nullable=True))

### 4e7a9c2b1f6d <- 8c2f9a6d1e7b

migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:1

- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:23: op.create_table('stock_receipts', sa.Column('id', sa.UUID(), nullable=False), sa.Column('business_id', sa.UUID(), nullable=False), sa.Column('supplier_id', sa.UUID(), nullable=False), sa.Column('receipt_date', sa.Date(), nullable=False), sa.Column('reference', sa.String(length=255), nullable=True), sa.Column('notes', sa.Text(), nullable=True), sa.Column('total_cost', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('status', sa.String(length=50), server_default='completed', nullable=False), sa.Column('created_by', sa.UUID(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['business_id'], ['businesses.id']), sa.ForeignKeyConstraint(['created_by'], ['profiles.id']), sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id']), sa.PrimaryKeyConstraint('id'))
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:56: op.create_index('ix_stock_receipts_business_receipt_date', 'stock_receipts', ['business_id', 'receipt_date'])
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:61: op.create_index('ix_stock_receipts_business_supplier', 'stock_receipts', ['business_id', 'supplier_id'])
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:67: op.create_table('stock_receipt_items', sa.Column('id', sa.UUID(), nullable=False), sa.Column('stock_receipt_id', sa.UUID(), nullable=False), sa.Column('product_id', sa.UUID(), nullable=False), sa.Column('quantity', sa.Numeric(precision=14, scale=3), nullable=False), sa.Column('unit_cost', sa.Numeric(precision=12, scale=2), nullable=False), sa.Column('line_total', sa.Numeric(precision=14, scale=2), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.ForeignKeyConstraint(['product_id'], ['products.id']), sa.ForeignKeyConstraint(['stock_receipt_id'], ['stock_receipts.id']), sa.PrimaryKeyConstraint('id'))
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:85: op.create_index('ix_stock_receipt_items_stock_receipt_id', 'stock_receipt_items', ['stock_receipt_id'])
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:90: op.create_index('ix_stock_receipt_items_product_id', 'stock_receipt_items', ['product_id'])
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:96: op.add_column('inventory_movements', sa.Column('stock_receipt_id', sa.UUID(), nullable=True))
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:100: op.add_column('inventory_movements', sa.Column('stock_receipt_item_id', sa.UUID(), nullable=True))
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:104: op.create_foreign_key('fk_inventory_movements_stock_receipt_id', 'inventory_movements', 'stock_receipts', ['stock_receipt_id'], ['id'])
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:111: op.create_foreign_key('fk_inventory_movements_stock_receipt_item_id', 'inventory_movements', 'stock_receipt_items', ['stock_receipt_item_id'], ['id'])
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:118: op.create_index('ix_inventory_movements_stock_receipt_id', 'inventory_movements', ['stock_receipt_id'])
- migrations/versions/4e7a9c2b1f6d_add_stock_receipts_tables.py:123: op.create_index('ix_inventory_movements_stock_receipt_item_id', 'inventory_movements', ['stock_receipt_item_id'])

### 6b9d2f4a8c1e <- 4e7a9c2b1f6d

migrations/versions/6b9d2f4a8c1e_add_customer_crm_fields.py:1

- migrations/versions/6b9d2f4a8c1e_add_customer_crm_fields.py:23: op.add_column('customers', sa.Column('customer_type', sa.String(length=50), server_default='individual', nullable=False))
- migrations/versions/6b9d2f4a8c1e_add_customer_crm_fields.py:32: op.add_column('customers', sa.Column('notes', sa.Text(), nullable=True))
- migrations/versions/6b9d2f4a8c1e_add_customer_crm_fields.py:36: op.create_index('ix_orders_business_customer_status_created_at', 'orders', ['business_id', 'customer_id', 'status', 'created_at'])

### 7c3a1d9e5b2f <- 6b9d2f4a8c1e

migrations/versions/7c3a1d9e5b2f_add_supplier_notes.py:1

- migrations/versions/7c3a1d9e5b2f_add_supplier_notes.py:23: op.add_column('suppliers', sa.Column('notes', sa.Text(), nullable=True))

### 8f1e2d3c4b5a <- 7c3a1d9e5b2f

migrations/versions/8f1e2d3c4b5a_add_platform_admin_flag.py:1

- migrations/versions/8f1e2d3c4b5a_add_platform_admin_flag.py:23: op.add_column('profiles', sa.Column('is_platform_admin', sa.Boolean(), server_default=sa.text('false'), nullable=False))
- migrations/versions/8f1e2d3c4b5a_add_platform_admin_flag.py:32: op.create_index('ix_profiles_business_status', 'profiles', ['business_id', 'status'])

## Schema/migration consistency and readiness

All 20 model tables have creation migrations. Reporting/profile/customer/receipt indexes and settings/CRM/supplier-note changes have migration coverage. Initial businesses.name/status are unbounded String (migrations/versions/35fcc01ada87_create_businesses_table.py:24), while app/models/business.py:21 and :84 bound them to 255/50. Python defaults are not generally server defaults; raw inserts must supply many fields. No migration test establishes fresh-install/upgrade behavior.

No RLS enablement/policy, auth-user sync trigger, default-role/permission seed or posting trigger was found. External deployed controls remain unverified.

Retain UUIDs, scoped services, NUMERIC monetary snapshots, append-oriented ledger APIs, atomic posting flows and migrations. Build financial accounts/subledgers, allocations, cash accounts, balanced journal lines, fiscal periods, source-posting uniqueness, reversals and reconciliation when approved.

Use additive future migrations. Preserve transaction IDs/invoice numbers. Profile approved isolated data before tenant composite FKs, SKU/barcode uniqueness and amount checks. Backfill snapshots only from trustworthy history; current values are not proof of original values. Represent unknown history explicitly. Reconcile opening quantities and AR/AP against owner-approved balances; do not fabricate historical receipts/cost layers.
