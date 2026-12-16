from app.schemas.inventory import OpeningStockPayload
from decimal import Decimal
from typing import Optional, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ProductCreate(BaseModel):
    opening_stock: OpeningStockPayload | None = None
    category_id: Optional[UUID] = None
    brand_id: Optional[UUID] = None
    unit_id: Optional[UUID] = None
    size_id: Optional[UUID] = None
    colour_id: Optional[UUID] = None
    description: Optional[str] = Field(default=None, max_length=10000)
    model_number: Optional[str] = Field(default=None, max_length=100)
    manufacturer_reference: Optional[str] = Field(default=None, max_length=100)
    wholesale_price: Optional[Decimal] = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )

    @field_validator(
        "description", "model_number",
        "manufacturer_reference", mode="before",
    )
    @classmethod
    def normalize_optional_text(cls, value):
        return (value.strip() or None) if isinstance(value, str) else value

    name: str = Field(min_length=1, max_length=255)
    sku: Optional[str] = Field(default=None, max_length=100)

    @field_validator("sku", mode="before")
    @classmethod
    def normalize_create_sku(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value

    barcode: Optional[str] = Field(default=None, max_length=100)
    cost_price: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=2)
    selling_price: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=2)
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0, max_digits=5, decimal_places=2)
    low_stock_threshold: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=3)

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("barcode", mode="before")
    @classmethod
    def normalize_barcode(cls, value):
        return (value.strip() or None) if isinstance(value, str) else value


class ProductUpdate(BaseModel):
    category_id: Optional[UUID] = None
    brand_id: Optional[UUID] = None
    unit_id: Optional[UUID] = None
    size_id: Optional[UUID] = None
    colour_id: Optional[UUID] = None
    description: Optional[str] = Field(default=None, max_length=10000)
    model_number: Optional[str] = Field(default=None, max_length=100)
    manufacturer_reference: Optional[str] = Field(default=None, max_length=100)
    wholesale_price: Optional[Decimal] = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )

    @field_validator(
        "description", "model_number",
        "manufacturer_reference", mode="before",
    )
    @classmethod
    def normalize_optional_text(cls, value):
        return (value.strip() or None) if isinstance(value, str) else value

    name: Optional[str] = Field(default=None, min_length=1)
    sku: Optional[str] = Field(default=None, min_length=1, max_length=100)

    @field_validator("sku", mode="before")
    @classmethod
    def normalize_update_sku(cls, value):
        if value is None:
            raise ValueError("SKU cannot be null")
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("SKU cannot be blank")
        return value

    barcode: Optional[str] = Field(default=None, max_length=100)

    @field_validator("barcode", mode="before")
    @classmethod
    def normalize_barcode(cls, value):
        return (value.strip() or None) if isinstance(value, str) else value
    cost_price: Optional[Decimal] = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    selling_price: Optional[Decimal] = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    tax_rate: Optional[Decimal] = Field(default=None, ge=0, max_digits=5, decimal_places=2)
    status: Optional[Literal["active", "archived"]] = None
    low_stock_threshold: Optional[Decimal] = Field(
        default=None, ge=0, max_digits=14, decimal_places=3
    )

    @field_validator(
        "name", "cost_price", "selling_price",
        "tax_rate", "status", "low_stock_threshold",
        mode="before",
    )
    @classmethod
    def reject_explicit_null(cls, value):
        if value is None:
            raise ValueError("Field cannot be null")
        return value

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value):
        if isinstance(value, str):
            value = value.strip()
            if not value or len(value) > 255:
                raise ValueError("Invalid product name")
        return value
