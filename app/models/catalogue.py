import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, Index, String,
    UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class CatalogueAttribute:
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    business_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("businesses.id"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(
        String(100), nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(50), nullable=False,
        default="active", server_default="active",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


def catalogue_constraints(table):
    return (
        CheckConstraint(
            "name !~ '^[[:space:]]*$'",
            name=f"ck_{table}_name_nonblank",
        ).ddl_if(dialect="postgresql"),
        CheckConstraint(
            "status IN ('active', 'archived')",
            name=f"ck_{table}_status",
        ),
        UniqueConstraint(
            "business_id", "id",
            name=f"uq_{table}_business_id",
        ),
        Index(
            f"uq_{table}_business_name",
            "business_id",
            text("lower(btrim(name))"),
            unique=True,
        ).ddl_if(dialect="postgresql"),
    )


class Brand(CatalogueAttribute, Base):
    __tablename__ = "brands"
    __table_args__ = catalogue_constraints("brands")


class Unit(CatalogueAttribute, Base):
    __tablename__ = "units"
    __table_args__ = catalogue_constraints("units")


class Size(CatalogueAttribute, Base):
    __tablename__ = "sizes"
    __table_args__ = catalogue_constraints("sizes")


class Colour(CatalogueAttribute, Base):
    __tablename__ = "colours"
    __table_args__ = catalogue_constraints("colours")
