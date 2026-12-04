"""Tenant-scoped seat reservation and durable provider-invite intent."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKeyConstraint, Index, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class EmployeeInvitation(Base):
    __tablename__ = "employee_invitations"
    __table_args__ = (
        ForeignKeyConstraint(["business_id", "invited_by"],
                             ["profiles.business_id", "profiles.id"],
                             name="fk_employee_invitation_actor_tenant"),
        ForeignKeyConstraint(["business_id", "role_id"],
                             ["roles.business_id", "roles.id"],
                             name="fk_employee_invitation_role_tenant"),
        Index("ix_employee_invitation_tenant_email", "business_id", "email"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    invited_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(50))
    designation: Mapped[str | None] = mapped_column(String(100))
    address: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    auth_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    activation_claim: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    reserved_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
