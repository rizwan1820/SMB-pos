"""Exact stock units shared by all posting requests."""
import json
from decimal import Decimal
from typing import Annotated

from fastapi import Request
from fastapi.routing import APIRoute
from pydantic import AfterValidator, Field

MAX_QUANTITY = Decimal("99999999999.999")
UNIT = Decimal("0.001")
QUANTITY_ERROR = "Quantity must be positive, at most 99999999999.999, and exactly representable with three decimal places."


def exact_quantity(value: Decimal) -> Decimal:
    if not value.is_finite() or not 0 < value <= MAX_QUANTITY:
        raise ValueError(QUANTITY_ERROR)
    stored = value.quantize(UNIT)
    if stored != value:
        raise ValueError(QUANTITY_ERROR)
    return stored


StockQuantity = Annotated[Decimal, Field(gt=0, le=MAX_QUANTITY), AfterValidator(exact_quantity)]


class _FractionLiteral(str):
    """Distinguish numeric JSON tokens from quoted values during parsing."""


def _decode_object(fields):
    for key, value in fields.items():
        if isinstance(value, _FractionLiteral):
            fields[key] = str(value) if key in {"quantity", "unit_cost", "opening_unit_cost", "discount_amount"} else float(value)
    return fields


def _invalid_constant(token):
    raise json.JSONDecodeError("Invalid JSON number", token, 0)


class StockRequest(Request):
    async def json(self):
        # Starlette normally decodes fractional JSON literals to binary floats.
        # Preserve every input digit for Pydantic's representability check.
        return json.loads(await self.body(), parse_float=_FractionLiteral, parse_constant=_invalid_constant, object_hook=_decode_object)


class StockRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request):
            if request.method == "POST":
                request = StockRequest(request.scope, request.receive)
            return await handler(request)

        return handle
