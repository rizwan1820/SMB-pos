from enum import Enum
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.stock_quantity import StockQuantity, MAX_QUANTITY


class PaymentMethod(str, Enum):
    cash = "cash"
    card = "card"
    other = "other"


class CheckoutItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: UUID
    quantity: StockQuantity


class CheckoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    customer_id: UUID | None = None

    items: list[CheckoutItem] = Field(
        min_length=1
    )

    discount_amount: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
    )

    payment_method: PaymentMethod
    payment_reference: str | None = None

    @model_validator(mode="after")
    def combined_quantities_fit_storage(self):
        totals = {}
        for item in self.items:
            total = totals.get(item.product_id, Decimal(0)) + item.quantity
            if total > MAX_QUANTITY:
                raise ValueError("Combined quantity for a product exceeds 99999999999.999.")
            totals[item.product_id] = total
        return self
