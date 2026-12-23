from uuid import UUID
from typing import Literal

from fastapi import APIRouter, Depends, Header, Query

from app.auth.dependencies import get_current_user, get_tenant_read
from app.schemas.supplier import (
    SupplierCreate,
    SupplierVersionedUpdate,
    SupplierArchive,
    SupplierReactivate,
    SupplierRegistrationResponse,
    SupplierListItem,
    SupplierProfileResponse,
    SupplierListPage,
    SupplierStatus,
    SupplierDirectoryStatus,
    SupplierCategoryCreate,
    SupplierCategoryUpdate,
    SupplierCategoryResponse,
    SupplierCategoryPage,
)
from app.services import supplier_service, supplier_category_service


router = APIRouter()


@router.get(
    "/suppliers",
    response_model=list[SupplierListItem] | SupplierListPage,
)
def get_suppliers(
    verified=Depends(get_tenant_read, scope="function"),
    search: str = Query("", max_length=255),
    active_only: bool = False,
    category_id: UUID | None = None,
    status: SupplierDirectoryStatus | None = None,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    include_total: bool = False,
    sort_by: Literal[
        "name", "contact_person", "phone", "email",
        "status", "city", "created_at", "updated_at",
    ] = "name",
    sort_order: Literal["asc", "desc"] = "asc",
):
    current_user, db = verified
    return supplier_service.get_suppliers_in_transaction(
        db, current_user, search, active_only, limit, offset,
        include_total=include_total,
        sort_by=sort_by,
        sort_order=sort_order,
        category_id=category_id,
        status=status,
    )


@router.post(
    "/suppliers",
    response_model=SupplierRegistrationResponse,
)
def create_supplier(
    supplier: SupplierCreate,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    current_user=Depends(get_current_user),
):
    return supplier_service.create_supplier(
        supplier,
        current_user,
        idempotency_key,
    )


@router.get(
    "/suppliers/{supplier_id}",
    response_model=SupplierProfileResponse,
)
def get_supplier_profile(
    supplier_id: UUID,
    verified=Depends(get_tenant_read, scope="function"),
):
    actor, db = verified

    return supplier_service.get_supplier_profile(
        db, actor, supplier_id
    )


@router.patch(
    "/suppliers/{supplier_id}",
    response_model=SupplierListItem,
)
def update_supplier(
    supplier_id: UUID,
    supplier: SupplierVersionedUpdate,
    current_user=Depends(get_current_user),
):
    return supplier_service.update_supplier(
        supplier_id, supplier, current_user
    )


@router.patch(
    "/suppliers/{supplier_id}/archive",
    response_model=SupplierListItem,
)
def archive_supplier(
    supplier_id: UUID,
    payload: SupplierArchive,
    current_user=Depends(get_current_user),
):
    return supplier_service.archive_supplier(
        supplier_id, payload, current_user
    )


@router.patch(
    "/suppliers/{supplier_id}/reactivate",
    response_model=SupplierListItem,
)
def reactivate_supplier(
    supplier_id: UUID,
    payload: SupplierReactivate,
    current_user=Depends(get_current_user),
):
    return supplier_service.reactivate_supplier(
        supplier_id, payload, current_user
    )


@router.get(
    "/supplier-categories",
    response_model=list[SupplierCategoryResponse] | SupplierCategoryPage,
)
def get_supplier_categories(
    verified=Depends(get_tenant_read, scope="function"),
    search: str = Query("", max_length=100),
    status: SupplierStatus | None = None,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    include_total: bool = True,
    sort_by: Literal[
        "name", "status", "created_at", "updated_at",
    ] = "name",
    sort_order: Literal["asc", "desc"] = "asc",
):
    actor, db = verified

    return supplier_category_service.list_categories(
        db, actor,
        search=search,
        status=status,
        limit=limit,
        offset=offset,
        include_total=include_total,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/supplier-categories/{category_id}",
    response_model=SupplierCategoryResponse,
)
def get_supplier_category_profile(
    category_id: UUID,
    verified=Depends(get_tenant_read, scope="function"),
):
    actor, db = verified

    return supplier_category_service.get_category_profile(
        db, actor, category_id
    )


@router.post(
    "/supplier-categories",
    response_model=SupplierCategoryResponse,
    status_code=201,
)
def create_supplier_category(
    payload: SupplierCategoryCreate,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    current_user=Depends(get_current_user),
):
    return supplier_category_service.create_category(
        payload, current_user, idempotency_key
    )


@router.patch(
    "/supplier-categories/{category_id}",
    response_model=SupplierCategoryResponse,
)
def update_supplier_category(
    category_id: UUID,
    payload: SupplierCategoryUpdate,
    current_user=Depends(get_current_user),
):
    return supplier_category_service.mutate_category(
        category_id, payload, current_user
    )


@router.patch(
    "/supplier-categories/{category_id}/archive",
    response_model=SupplierCategoryResponse,
)
def archive_supplier_category(
    category_id: UUID,
    payload: SupplierArchive,
    current_user=Depends(get_current_user),
):
    return supplier_category_service.mutate_category(
        category_id, payload, current_user,
        archive=True,
    )
