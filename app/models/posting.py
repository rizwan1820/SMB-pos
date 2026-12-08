from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, JSON, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class PostingRequest(Base):
    __tablename__ = "posting_requests"
    __table_args__ = (
        ForeignKeyConstraint(["business_id", "actor_id"], ["profiles.business_id", "profiles.id"]),
        ForeignKeyConstraint(["business_id", "order_id"], ["orders.business_id", "orders.id"]),
        UniqueConstraint("business_id", "operation", "order_id"),
        CheckConstraint("(order_id IS NULL) = (result IS NULL)"),
    )

    business_id: Mapped[UUID] = mapped_column(primary_key=True)
    operation: Mapped[str] = mapped_column(String(64), primary_key=True)
    request_key: Mapped[UUID] = mapped_column(primary_key=True)
    actor_id: Mapped[UUID]
    fingerprint: Mapped[str] = mapped_column(String(64))
    order_id: Mapped[UUID | None]
    result: Mapped[dict | None] = mapped_column(JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class InvoiceCounter(Base):
    __tablename__ = "invoice_counters"
    __table_args__ = (CheckConstraint("last_value >= 0"),)
    business_id: Mapped[UUID] = mapped_column(ForeignKey("businesses.id"), primary_key=True)
    document_type: Mapped[str] = mapped_column(String(64), primary_key=True)
    period: Mapped[str] = mapped_column(String(32), primary_key=True)
    last_value: Mapped[int] = mapped_column(BigInteger)
