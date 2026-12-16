from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import get_tenant_read
from app.auth.permissions import require_permission
from app.schemas.catalogue import CatalogueCreate, CatalogueUpdate
from app.services import catalogue_service


router = APIRouter(prefix="/catalogue", tags=["Catalogue"])

Resource = Literal["brands", "units", "sizes", "colours"]


@router.get("/{resource}")
def get_attributes(
    resource: Resource,
    verified=Depends(get_tenant_read, scope="function"),
    search: str = Query(default="", max_length=100),
    status: Literal["active", "archived"] | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    sort_by: Literal["name", "status"] = "name",
    sort_order: Literal["asc", "desc"] = "asc",
    include_total: bool = True,
):
    actor, db = verified

    return catalogue_service.list_attributes(
        db, actor, resource,
        search=search,
        status=status,
        limit=limit,
        offset=offset,
        sort_by=sort_by,
        sort_order=sort_order,
        include_total=include_total,
    )


@router.post("/{resource}", status_code=201)
def create_attribute(
    resource: Resource,
    payload: CatalogueCreate,
    verified=Depends(
        require_permission("products.create"),
        scope="function",
    ),
):
    return catalogue_service.create_attribute(
        resource, payload, verified[0]
    )


@router.patch("/{resource}/{attribute_id}")
def update_attribute(
    resource: Resource,
    attribute_id: UUID,
    payload: CatalogueUpdate,
    verified=Depends(
        require_permission("products.update"),
        scope="function",
    ),
):
    return catalogue_service.mutate_attribute(
        resource, attribute_id, verified[0],
        payload=payload,
    )


@router.patch("/{resource}/{attribute_id}/archive")
def archive_attribute(
    resource: Resource,
    attribute_id: UUID,
    verified=Depends(
        require_permission("products.update"),
        scope="function",
    ),
):
    return catalogue_service.mutate_attribute(
        resource, attribute_id, verified[0],
        archive=True,
    )
