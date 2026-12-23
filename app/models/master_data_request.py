from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    JSON,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class MasterDataRequest(Base):
    __tablename__ = "master_data_requests"

    __table_args__ = (
        ForeignKeyConstraint(
            ["business_id", "actor_id"],
            ["profiles.business_id", "profiles.id"],
            name="fk_master_data_request_actor",
        ),
        CheckConstraint(
            "operation IN ('supplier_create', 'supplier_category_create')",
            name="ck_master_data_request_operation",
        ),
        CheckConstraint(
            "length(fingerprint) = 64",
            name="ck_master_data_request_fingerprint",
        ),
    )

    business_id: Mapped[UUID] = mapped_column(primary_key=True)
    actor_id: Mapped[UUID] = mapped_column(primary_key=True)

    operation: Mapped[str] = mapped_column(
        String(64), primary_key=True
    )

    request_key: Mapped[UUID] = mapped_column(primary_key=True)

    fingerprint: Mapped[str] = mapped_column(
        String(64), nullable=False
    )

    result: Mapped[dict | None] = mapped_column(
        JSON(none_as_null=True).with_variant(
            JSONB(none_as_null=True), "postgresql"
        )
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
