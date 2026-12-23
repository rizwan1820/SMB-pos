import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKeyConstraint, Boolean, DateTime, ForeignKey, Index, Numeric, String, Text, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Product(Base):
    __tablename__ = "products"

    __table_args__ = (
        ForeignKeyConstraint(
            ["business_id", "brand_id"],
            ["brands.business_id", "brands.id"],
            name="fk_products_tenant_brand_id",
        ),
        Index(
            "ix_products_business_brand_id",
            "business_id", "brand_id",
        ),
        ForeignKeyConstraint(
            ["business_id", "unit_id"],
            ["units.business_id", "units.id"],
            name="fk_products_tenant_unit_id",
        ),
        Index(
            "ix_products_business_unit_id",
            "business_id", "unit_id",
        ),
        ForeignKeyConstraint(
            ["business_id", "size_id"],
            ["sizes.business_id", "sizes.id"],
            name="fk_products_tenant_size_id",
        ),
        Index(
            "ix_products_business_size_id",
            "business_id", "size_id",
        ),
        ForeignKeyConstraint(
            ["business_id", "colour_id"],
            ["colours.business_id", "colours.id"],
            name="fk_products_tenant_colour_id",
        ),
        Index(
            "ix_products_business_colour_id",
            "business_id", "colour_id",
        ),
        CheckConstraint(
            "wholesale_price IS NULL OR wholesale_price >= 0",
            name="ck_products_wholesale_nonnegative",
        ),
        CheckConstraint(
            "parent_product_id IS NULL AND variant_mode = 'simple'",
            name="ck_products_variant_foundation",
        ),
        CheckConstraint(
            "track_inventory IS TRUE",
            name="ck_products_tracking_foundation",
        ),
        Index(
            "uq_products_business_active_barcode",
            "business_id",
            text("btrim(barcode)"),
            unique=True,
            postgresql_where=text(
                "status = 'active' AND barcode IS NOT NULL "
                "AND btrim(barcode) <> ''"
            ),
        ).ddl_if(dialect="postgresql"),
        Index(
            "uq_products_business_normalized_sku",
            "business_id",
            text("lower(btrim(sku))"),
            unique=True,
        ).ddl_if(dialect="postgresql"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id"),
        nullable=False
    )

    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id"),
        nullable=True
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    sku: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    barcode: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    cost_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    selling_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    tax_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="active"
    )

    low_stock_threshold: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False,
        default=0
    )


    brand_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    unit_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    size_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    colour_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    parent_product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    variant_mode: Mapped[str] = mapped_column(
        String(20), nullable=False,
        default="simple", server_default="simple"
    )

    track_inventory: Mapped[bool] = mapped_column(
        Boolean, nullable=False,
        default=True, server_default=text("true")
    )

    description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    model_number: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    manufacturer_reference: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    wholesale_price: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
