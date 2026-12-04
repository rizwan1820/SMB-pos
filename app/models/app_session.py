import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKeyConstraint, Integer, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class AppSession(Base):
    __tablename__ = "app_sessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["business_id", "profile_id"], ["profiles.business_id", "profiles.id"],
            name="fk_app_sessions_profile_tenant",
        ),
    )

    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    business_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    epoch: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
