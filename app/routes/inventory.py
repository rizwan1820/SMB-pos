from typing import Literal
from pydantic import BaseModel
from uuid import UUID

from app.schemas.stock_quantity import StockRoute

from fastapi import APIRouter, Depends, Header, Query

from app.auth.dependencies import get_current_user
from app.schemas.inventory import (
    OpeningStockCreate,
    StockAdjustmentCreate,
    StockReceiveCreate
)
from app.schemas.stock_receipt import (
    StockReceiptCreate,
    StockReceiptDetail,
    StockReceiptListItem,
)
from app.services import inventory_service, stock_receipt_service

router = APIRouter(route_class=StockRoute)


@router.post("/inventory/opening-stock")
def create_opening_stock(
    stock: OpeningStockCreate,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    current_user=Depends(get_current_user)
):
    return inventory_service.create_opening_stock(
        stock,
        current_user, idempotency_key
    )


@router.post("/inventory/receive")
def receive_stock(
    stock: StockReceiveCreate,
    current_user=Depends(get_current_user)
):
    return inventory_service.receive_stock(
        stock,
        current_user
    )


@router.post("/inventory/receipts", response_model=StockReceiptDetail)
def create_stock_receipt(
    receipt: StockReceiptCreate,
    current_user=Depends(get_current_user)
):
    return stock_receipt_service.create_stock_receipt(
        receipt,
        current_user
    )


class StockReceiptPage(BaseModel):
    items: list[StockReceiptListItem]
    total: int
    limit: int
    offset: int


@router.get("/inventory/receipts", response_model=list[StockReceiptListItem] | StockReceiptPage)
def get_stock_receipts(current_user=Depends(get_current_user), limit: int = Query(25, ge=1, le=100),
                       offset: int = Query(0, ge=0), include_total: bool = False,
                       search: str | None = Query(None, max_length=200),
                       sort_by: Literal["receipt_date", "supplier_name", "total_cost"] = "receipt_date",
                       sort_order: Literal["asc", "desc"] = "desc"):
    return stock_receipt_service.get_stock_receipts(current_user, limit, offset, include_total, search, sort_by, sort_order)


@router.get(
    "/inventory/receipts/{receipt_id}",
    response_model=StockReceiptDetail
)
def get_stock_receipt(
    receipt_id: UUID,
    current_user=Depends(get_current_user)
):
    return stock_receipt_service.get_stock_receipt(
        receipt_id,
        current_user
    )


@router.get("/inventory/low-stock")
def get_low_stock_products(limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0), current_user=Depends(get_current_user),
                           include_total: bool = False, search: str | None = Query(None, max_length=200),
                           sort_by: Literal["name", "sku", "current_stock"] = "name",
                           sort_order: Literal["asc", "desc"] = "asc"):
    return inventory_service.get_low_stock_products(current_user, limit, offset, include_total, search, sort_by, sort_order)


@router.get("/inventory/products/{product_id}/stock")
def get_product_stock(
    product_id: UUID,
    current_user=Depends(get_current_user)
):
    return inventory_service.get_product_stock(
        product_id,
        current_user
    )


@router.get("/inventory/products/{product_id}/movements")
def get_product_movements(
    product_id: UUID,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    include_total: bool = False, search: str | None = Query(None, max_length=200),
    sort_by: Literal["created_at", "movement_type", "quantity"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
    current_user=Depends(get_current_user)
):
    return inventory_service.get_product_movements(
        product_id,
        current_user, limit, offset, include_total, search, sort_by, sort_order
    )


@router.post("/inventory/adjust")
def adjust_stock(
    adjustment: StockAdjustmentCreate,
    current_user=Depends(get_current_user)
):
    return inventory_service.adjust_stock(
        adjustment,
        current_user
    )
