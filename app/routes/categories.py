from fastapi import APIRouter, Depends, Query
from typing import Literal
from uuid import UUID

from app.auth.dependencies import get_current_user, get_tenant_read
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.services import category_service


router = APIRouter()


@router.post("/categories")
def create_category(
    category: CategoryCreate,
    current_user=Depends(get_current_user)
):
    return category_service.create_category(
        category,
        current_user
    )

@router.get("/categories")
def get_categories(
    verified=Depends(get_tenant_read, scope="function"),
    include_total: bool = False,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    search: str = "",
    sort_by: Literal["name", "status"] = "name",
    sort_order: Literal["asc", "desc"] = "asc",
):
    current_user, db = verified
    return category_service.get_categories_in_transaction(
        db, current_user,
        include_total=include_total,
        limit=limit,
        offset=offset,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.patch("/categories/{category_id}")
def update_category(
    category_id: UUID,
    category: CategoryUpdate,
    current_user=Depends(get_current_user)
):
    return category_service.update_category(
        category_id,
        category,
        current_user
    )


@router.patch("/categories/{category_id}/archive")
def archive_category(
    category_id: UUID,
    current_user=Depends(get_current_user)
):
    return category_service.archive_category(
        category_id,
        current_user
    )
