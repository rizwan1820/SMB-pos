import uuid
from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey,
    ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, FetchedValue, func)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        ForeignKeyConstraint(
            ["business_id", "category_id"],
            ["supplier_categories.business_id", "supplier_categories.id"],
            name="fk_suppliers_tenant_category",
        ),
        CheckConstraint("version >= 1", name="ck_suppliers_version"),
        UniqueConstraint(
            "business_id", "supplier_code",
            name="uq_suppliers_business_code",
        ),
        CheckConstraint(
            "supplier_code ~ '^SUP-[0-9]{6,19}$'",
            name="ck_suppliers_code_format",
        ).ddl_if(dialect="postgresql"),

        Index(
            "ix_suppliers_business_category",
            "business_id", "category_id", "name", "id",
        ),
        Index(
            "ix_suppliers_business_status_name",
            "business_id", "status", "name", "id",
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

    supplier_code: Mapped[str] = mapped_column(
        String(23),
        nullable=False,
        server_default=FetchedValue(),
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    contact_person: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    phone: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    address: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="1"
    )

    alternative_phone: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )

    cnic: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )

    ntn: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )

    strn: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )

    city: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    province: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    country: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    postcode: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )

    tax_registration_status: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )

    payment_terms: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="active"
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
