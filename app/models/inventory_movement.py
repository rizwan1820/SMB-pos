import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, CheckConstraint, text, DateTime, ForeignKey, Index, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    __table_args__ = (
        CheckConstraint("\n(opening_unit_cost IS NULL AND effective_date IS NULL)\nOR (\n    movement_type = 'opening'\n    AND opening_unit_cost IS NOT NULL\n    AND opening_unit_cost >= 0\n    AND effective_date IS NOT NULL\n    AND quantity > 0\n)\n", name="ck_inventory_opening_snapshot"),
        Index(
            "uq_inventory_single_opening",
            "business_id", "product_id",
            unique=True,
            postgresql_where=text("movement_type = 'opening'"),
            sqlite_where=text("movement_type = 'opening'"),
        ),
        Index(
            "ix_inventory_movements_business_product_cover",
            "business_id",
            "product_id",
            postgresql_include=["quantity"],
        ),
        Index(
            "ix_inventory_movements_business_product",
            "business_id",
            "product_id",
        ),
        Index(
            "ix_inventory_movements_stock_receipt_id",
            "stock_receipt_id",
        ),
        Index(
            "ix_inventory_movements_stock_receipt_item_id",
            "stock_receipt_item_id",
        ),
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

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False
    )

    movement_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False
    )

    opening_unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)

    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    reference: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    stock_receipt_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stock_receipts.id"),
        nullable=True
    )

    stock_receipt_item_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stock_receipt_items.id"),
        nullable=True
    )

    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id"),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
