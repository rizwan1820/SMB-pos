from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel, ConfigDict, Field, field_validator,
)


SupplierStatus = Literal["active", "archived"]
SupplierDirectoryStatus = Literal["active", "inactive", "archived"]


class SupplierBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator(
        "name", "contact_person", "phone",
        "alternative_phone", "email", "address",
        "cnic", "ntn", "strn", "city", "province",
        "country", "postcode", "tax_registration_status",
        "payment_terms", "notes",
        mode="before", check_fields=False,
    )
    @classmethod
    def trim_text(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value


class SupplierOptionalFields(SupplierBase):
    category_id: UUID | None = None
    contact_person: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    alternative_phone: str | None = Field(default=None, max_length=50)
    email: str | None = Field(default=None, max_length=255)
    address: str | None = Field(default=None, max_length=500)
    cnic: str | None = Field(default=None, max_length=50)
    ntn: str | None = Field(default=None, max_length=50)
    strn: str | None = Field(default=None, max_length=50)
    city: str | None = Field(default=None, max_length=100)
    province: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, max_length=100)
    postcode: str | None = Field(default=None, max_length=30)
    tax_registration_status: str | None = Field(default=None, max_length=50)
    payment_terms: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)


class SupplierCreate(SupplierOptionalFields):
    name: str = Field(min_length=1, max_length=255)
    country: str | None = Field(default="PK", max_length=100)


class SupplierUpdate(SupplierOptionalFields):
    name: str | None = Field(
        default=None, min_length=1, max_length=255
    )
    status: SupplierStatus | None = None

    @field_validator("name", "status")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Field cannot be null or blank")
        return value


class SupplierVersionedUpdate(SupplierUpdate):
    version: int = Field(strict=True, ge=1, le=2147483647)


class SupplierArchive(SupplierBase):
    version: int = Field(strict=True, ge=1, le=2147483647)


class SupplierReactivate(SupplierBase):
    version: int = Field(strict=True, ge=1, le=2147483647)


class SupplierCategoryCreate(SupplierBase):
    name: str = Field(min_length=1, max_length=100)


class SupplierCategoryUpdate(SupplierBase):
    name: str | None = Field(
        default=None, min_length=1, max_length=100
    )
    status: SupplierStatus | None = None
    version: int = Field(strict=True, ge=1, le=2147483647)

    @field_validator("name", "status")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Field cannot be null or blank")
        return value


class SupplierCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    status: SupplierStatus
    version: int
    created_at: datetime
    updated_at: datetime


class SupplierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    business_id: UUID
    supplier_code: str = Field(
        pattern=r"^SUP-[0-9]{6,19}$"
    )
    name: str
    category_id: UUID | None = None
    contact_person: str | None = None
    phone: str | None = None
    alternative_phone: str | None = None
    email: str | None = None
    address: str | None = None
    city: str | None = None
    province: str | None = None
    country: str | None = None
    postcode: str | None = None
    tax_registration_status: str | None = None
    payment_terms: str | None = None
    notes: str | None = None
    status: str
    version: int
    created_at: datetime
    updated_at: datetime


class SupplierListItem(SupplierResponse):
    cnic_masked: str | None = None
    ntn_masked: str | None = None
    strn_masked: str | None = None


class SupplierProfileResponse(SupplierListItem):
    category_name: str | None = None
    category_status: SupplierStatus | None = None


class SupplierListPage(BaseModel):
    items: list[SupplierListItem]
    total: int
    limit: int
    offset: int


class SupplierDetailResponse(SupplierResponse):
    cnic: str | None = None
    ntn: str | None = None
    strn: str | None = None


class SupplierDuplicateWarning(BaseModel):
    code: Literal["duplicate_name"] = "duplicate_name"
    message: str


def mask_supplier_identifier(value: str | None) -> str | None:
    if not value:
        return None
    if len(value) <= 4:
        return "*" * len(value)
    return "*" * (len(value) - 4) + value[-4:]


class SupplierRegistrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    supplier_code: str = Field(
        pattern=r"^SUP-[0-9]{6,19}$"
    )
    status: SupplierStatus
    version: int
    warnings: list[SupplierDuplicateWarning] = Field(
        default_factory=list
    )


class SupplierCategoryPage(BaseModel):
    items: list[SupplierCategoryResponse]
    total: int
    limit: int
    offset: int
