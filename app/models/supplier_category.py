import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, Index,
    Integer, String, UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class SupplierCategory(Base):
    __tablename__ = "supplier_categories"
    __table_args__ = (
        UniqueConstraint(
            "business_id", "id",
            name="uq_supplier_categories_business_id",
        ),
        CheckConstraint(
            "name !~ '^[[:space:]]*$'",
            name="ck_supplier_categories_name_nonblank",
        ).ddl_if(dialect="postgresql"),
        CheckConstraint(
            "length(trim(name, char(9,10,11,12,13,32))) > 0",
            name="ck_supplier_categories_name_nonblank_sqlite",
        ).ddl_if(dialect="sqlite"),
        CheckConstraint(
            "status IN ('active', 'archived')",
            name="ck_supplier_categories_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_supplier_categories_version",
        ),
        Index(
            "uq_supplier_categories_business_name",
            "business_id", text("lower(btrim(name))"),
            unique=True,
        ).ddl_if(dialect="postgresql"),
        Index(
            "uq_supplier_categories_business_name_sqlite",
            "business_id", text("lower(trim(name))"),
            unique=True,
        ).ddl_if(dialect="sqlite"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("businesses.id"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="active"
    )

    version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="1"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False, server_default=func.now()
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False, server_default=func.now(),
        onupdate=func.now()
    )
