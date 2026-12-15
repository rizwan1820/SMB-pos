from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import get_current_user, get_tenant_read
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.services import customer_service


router = APIRouter()


@router.post("/customers")
def create_customer(
    customer: CustomerCreate,
    current_user=Depends(get_current_user)
):
    return customer_service.create_customer(
        customer,
        current_user
    )


@router.get("/customers")
def get_customers(
    active_only: bool = False,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None),
    include_total: bool = Query(default=False),
    sort_by: Literal["name", "phone", "email", "customer_type", "status"] = Query(default="name"),
    sort_order: Literal["asc", "desc"] = Query(default="asc"),
    verified=Depends(get_tenant_read, scope="function")
):
    actor, db = verified
    return customer_service.customers_in_transaction(
        db, actor,
        limit=limit, offset=offset, active_only=active_only,
        search=search,
        include_total=include_total,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/customers/{customer_id}")
def get_customer(
    customer_id: UUID,
    current_user=Depends(get_current_user)
):
    return customer_service.get_customer(
        customer_id,
        current_user
    )


@router.get("/customers/{customer_id}/profile")
def get_customer_profile(
    customer_id: UUID,
    limit: int = Query(25, ge=1, le=100),
    order_offset: int = Query(0, ge=0),
    return_offset: int = Query(0, ge=0),
    include_total: bool = False, search: str | None = Query(None, max_length=200),
    sort_by: Literal["created_at", "total_amount"] = "created_at", sort_order: Literal["asc", "desc"] = "desc",
    current_user=Depends(get_current_user)
):
    return customer_service.get_customer_profile(
        customer_id,
        current_user, limit, order_offset, return_offset, include_total, search, sort_by, sort_order
    )


@router.patch("/customers/{customer_id}")
def update_customer(
    customer_id: UUID,
    customer: CustomerUpdate,
    current_user=Depends(get_current_user)
):
    return customer_service.update_customer(
        customer_id,
        customer,
        current_user
    )


@router.patch("/customers/{customer_id}/archive")
def archive_customer(
    customer_id: UUID,
    current_user=Depends(get_current_user)
):
    return customer_service.archive_customer(
        customer_id,
        current_user
    )
