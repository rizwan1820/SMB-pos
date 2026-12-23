from app.auth.admin_policy import role_grants, ADMIN_PERMISSIONS
from typing import Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query

from app.auth.dependencies import get_current_user, get_tenant_read
from app.auth.permissions import require_permission
from app.schemas.product import ProductCreate, ProductUpdate
from app.schemas.supplier import SupplierListItem
from app.services import product_service


from app.schemas.stock_quantity import StockRoute

router = APIRouter(route_class=StockRoute)


@router.get("/products")
def get_products(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: Optional[str] = Query(default=None),
    category_id: Optional[UUID] = Query(default=None),
    status: Optional[str] = Query(default=None),
    include_total: bool = Query(default=False),
    include_permissions: bool = Query(default=False),
    barcode_priority: bool = Query(default=False),
    sort_by: Literal["name", "sku", "cost_price", "selling_price", "status"] = Query(default="name"),
    sort_order: Literal["asc", "desc"] = Query(default="asc"),
    verified=Depends(get_tenant_read, scope="function")
):
    actor, db = verified
    result = product_service.products_in_transaction(
        db, actor,
        limit=limit, offset=offset,
        search=search,
        category_id=category_id,
        status=status,
        include_total=include_total, barcode_priority=barcode_priority,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    if include_total and include_permissions:
        return {**result, "permissions": sorted(role_grants(db, actor.business_id, actor.role_id) & ADMIN_PERMISSIONS)}
    return result



@router.get("/products/catalogue-lookup")
def resolve_catalogue(
    resource: Literal["categories", "brands", "units", "sizes", "colours"],
    ids: list[UUID] = Query(min_length=1, max_length=100),
    verified=Depends(get_tenant_read, scope="function"),
):
    actor, db = verified
    return product_service.resolve_product_attributes(
        db, actor, resource, ids
    )


@router.post("/products")
def create_product(
    product: ProductCreate,
    idempotency_key: UUID | None = Header(default=None, alias="Idempotency-Key"),
    verified=Depends(require_permission("products.create"), scope="function")
):
    return product_service.create_product(
        product,
        verified[0], idempotency_key
    )


@router.patch("/products/{product_id}")
def update_product(
    product_id: UUID,
    product: ProductUpdate,
    verified=Depends(require_permission("products.update"), scope="function")
):
    return product_service.update_product(
        product_id,
        product,
        verified[0]
    )


@router.patch("/products/{product_id}/archive")
def archive_product(
    product_id: UUID,
    verified=Depends(require_permission("products.update"), scope="function")
):
    return product_service.archive_product(
        product_id,
        verified[0]
    )


@router.post("/products/{product_id}/suppliers/{supplier_id}")
def assign_supplier_to_product(
    product_id: UUID,
    supplier_id: UUID,
    verified=Depends(require_permission("products.update"), scope="function")
):
    return product_service.assign_supplier_to_product(
        product_id,
        supplier_id,
        verified[0]
    )


@router.get(
    "/products/{product_id}/suppliers",
    response_model=list[SupplierListItem],
)
def get_product_suppliers(
    product_id: UUID,
    verified=Depends(get_tenant_read)
):
    current_user, db = verified

    return product_service.get_suppliers_for_product_in_transaction(
        db,
        product_id,
        current_user
    )
