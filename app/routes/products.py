from typing import Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import get_current_user, get_tenant_read
from app.schemas.product import ProductCreate, ProductUpdate
from app.services import product_service


router = APIRouter()


@router.get("/products")
def get_products(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: Optional[str] = Query(default=None),
    category_id: Optional[UUID] = Query(default=None),
    status: Optional[str] = Query(default=None),
    include_total: bool = Query(default=False),
    barcode_priority: bool = Query(default=False),
    sort_by: Literal["name", "sku", "cost_price", "selling_price", "status"] = Query(default="name"),
    sort_order: Literal["asc", "desc"] = Query(default="asc"),
    verified=Depends(get_tenant_read, scope="function")
):
    actor, db = verified
    return product_service.products_in_transaction(
        db, actor,
        limit=limit, offset=offset,
        search=search,
        category_id=category_id,
        status=status,
        include_total=include_total, barcode_priority=barcode_priority,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("/products")
def create_product(
    product: ProductCreate,
    current_user=Depends(get_current_user)
):
    return product_service.create_product(
        product,
        current_user
    )


@router.patch("/products/{product_id}")
def update_product(
    product_id: UUID,
    product: ProductUpdate,
    current_user=Depends(get_current_user)
):
    return product_service.update_product(
        product_id,
        product,
        current_user
    )


@router.patch("/products/{product_id}/archive")
def archive_product(
    product_id: UUID,
    current_user=Depends(get_current_user)
):
    return product_service.archive_product(
        product_id,
        current_user
    )


@router.post("/products/{product_id}/suppliers/{supplier_id}")
def assign_supplier_to_product(
    product_id: UUID,
    supplier_id: UUID,
    current_user=Depends(get_current_user)
):
    return product_service.assign_supplier_to_product(
        product_id,
        supplier_id,
        current_user
    )


@router.get("/products/{product_id}/suppliers")
def get_product_suppliers(
    product_id: UUID,
    current_user=Depends(get_current_user)
):
    return product_service.get_suppliers_for_product(
        product_id,
        current_user
    )
