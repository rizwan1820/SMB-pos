from typing import Literal
from uuid import UUID

from app.schemas.stock_quantity import StockRoute

from fastapi import APIRouter, Query, Depends

from app.auth.dependencies import get_current_user
from app.schemas.return_schema import ReturnRequest
from app.services import return_service


router = APIRouter(route_class=StockRoute)


@router.post("/returns")
def create_return(
    return_data: ReturnRequest,
    current_user=Depends(get_current_user),
):
    return return_service.create_return(
        return_data,
        current_user,
    )


@router.get("/returns")
def get_returns(current_user=Depends(get_current_user), limit: int = Query(25, ge=1, le=100),
               offset: int = Query(0, ge=0), include_total: bool = False,
               search: str | None = Query(None, max_length=200),
               sort_by: Literal["created_at", "reason"] = "created_at", sort_order: Literal["asc", "desc"] = "desc"):
    return return_service.get_returns(current_user, limit, offset, include_total, search, sort_by, sort_order)


@router.get("/returns/{return_id}")
def get_return(
    return_id: UUID,
    current_user=Depends(get_current_user),
):
    return return_service.get_return(
        return_id,
        current_user,
    )
