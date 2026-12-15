from typing import Literal
from uuid import UUID

from app.schemas.stock_quantity import StockRoute

from fastapi import APIRouter, Query, Depends, Header

from app.auth.dependencies import get_current_user
from app.schemas.order import CheckoutRequest
from app.services import order_service


router = APIRouter(route_class=StockRoute)


@router.post("/checkout")
def checkout(
    checkout_data: CheckoutRequest,
    request_key: UUID = Header(alias="Idempotency-Key"),
    current_user=Depends(get_current_user),
):
    return order_service.checkout(
        checkout_data,
        current_user,
        request_key,
    )


@router.get("/orders")
def get_orders(current_user=Depends(get_current_user), limit: int = Query(25, ge=1, le=100),
               offset: int = Query(0, ge=0), include_total: bool = False,
               search: str | None = Query(None, max_length=200),
               sort_by: Literal["created_at", "total_amount", "status"] = "created_at", sort_order: Literal["asc", "desc"] = "desc"):
    return order_service.get_orders(current_user, limit, offset, include_total, search, sort_by, sort_order)


@router.get("/orders/{order_id}")
def get_order(
    order_id: UUID,
    current_user=Depends(get_current_user),
):
    return order_service.get_order(
        order_id,
        current_user,
    )


@router.get("/checkout/operations/{key}")
def checkout_status(key: UUID, current_user=Depends(get_current_user)):
    from app.services.posting import checkout_status
    return checkout_status(current_user, key)
