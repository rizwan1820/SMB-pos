from uuid import UUID
from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import get_current_user, get_tenant_read
from app.schemas.supplier import SupplierCreate, SupplierUpdate
from app.services import supplier_service


router = APIRouter()


@router.get("/suppliers")
def get_suppliers(
    verified=Depends(get_tenant_read, scope="function"),
    search: str = "",
    active_only: bool = False,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    include_total: bool = False,
    sort_by: Literal["name", "contact_person", "phone", "email", "status"] = "name",
    sort_order: Literal["asc", "desc"] = "asc",
):
    current_user, db = verified
    return supplier_service.get_suppliers_in_transaction(
        db, current_user, search, active_only, limit, offset,
        include_total=include_total,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("/suppliers")
def create_supplier(
    supplier: SupplierCreate,
    current_user=Depends(get_current_user)
):
    return supplier_service.create_supplier(
        supplier,
        current_user
    )


@router.patch("/suppliers/{supplier_id}")
def update_supplier(
    supplier_id: UUID,
    supplier: SupplierUpdate,
    current_user=Depends(get_current_user)
):
    return supplier_service.update_supplier(
        supplier_id,
        supplier,
        current_user
    )


@router.patch("/suppliers/{supplier_id}/archive")
def archive_supplier(
    supplier_id: UUID,
    current_user=Depends(get_current_user)
):
    return supplier_service.archive_supplier(
        supplier_id,
        current_user
    )
