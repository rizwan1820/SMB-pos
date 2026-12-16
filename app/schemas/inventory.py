from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.stock_quantity import StockQuantity


class OpeningStockPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quantity: StockQuantity
    opening_unit_cost: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    effective_date: date
    reference: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=10000)


class OpeningStockCreate(OpeningStockPayload):
    product_id: UUID


class StockReceiveCreate(BaseModel):
    product_id: UUID
    quantity: StockQuantity
    reference: str | None = None
    notes: str | None = None


class StockAdjustmentCreate(BaseModel):
    product_id: UUID
    adjustment_type: Literal[
        "adjustment_in",
        "adjustment_out",
        "damaged",
        "lost",
    ]
    quantity: StockQuantity
    reference: str | None = None
    notes: str | None = None

    @field_validator("reference", "notes")
    @classmethod
    def trim_optional_text(cls, value: str | None):
        if value is None:
            return None

        value = value.strip()
        return value or None

    @model_validator(mode="after")
    def require_reason_for_loss_events(self):
        if self.adjustment_type in {"damaged", "lost"} and not self.notes:
            raise ValueError("Notes are required for damaged or lost stock")

        return self
