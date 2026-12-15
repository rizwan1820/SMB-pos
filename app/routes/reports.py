from typing import Literal
from datetime import date

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import get_current_user, get_tenant_read
from app.schemas.report import ReportRange
from app.services import report_service


router = APIRouter()


@router.get("/reports/dashboard")
def get_dashboard_report(
    range: ReportRange = Query(default=ReportRange.today),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    verified=Depends(get_tenant_read, scope="function"),
):
    current_user, db = verified
    return report_service.dashboard_in_transaction(
        db,
        range,
        start_date,
        end_date,
        current_user,
    )


@router.get("/reports/sales")
def get_sales_report(
    range: ReportRange = Query(default=ReportRange.today),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
    include_total: bool = False, search: str | None = Query(None, max_length=200),
    sort_by: Literal["created_at", "total_amount"] = "created_at", sort_order: Literal["asc", "desc"] = "asc",
    current_user=Depends(get_current_user),
):
    return report_service.get_sales_report(
        range,
        start_date,
        end_date,
        current_user, limit, offset, include_total, search, sort_by, sort_order,
    )


@router.get("/reports/products")
def get_products_report(
    range: ReportRange = Query(default=ReportRange.today),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    include_total: bool = False, search: str | None = Query(None, max_length=200),
    sort_by: Literal["name", "sku"] = "name", sort_order: Literal["asc", "desc"] = "asc",
    current_user=Depends(get_current_user),
):
    return report_service.get_products_report(
        range,
        start_date,
        end_date,
        current_user, limit, offset, include_total, search, sort_by, sort_order,
    )


@router.get("/reports/customers")
def get_customers_report(
    range: ReportRange = Query(default=ReportRange.today),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user=Depends(get_current_user),
):
    return report_service.get_customers_report(
        range,
        start_date,
        end_date,
        current_user,
    )


@router.get("/reports/returns")
def get_returns_report(
    range: ReportRange = Query(default=ReportRange.today),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user=Depends(get_current_user),
):
    return report_service.get_returns_report(
        range,
        start_date,
        end_date,
        current_user,
    )


@router.get("/reports/inventory")
def get_inventory_report(current_user=Depends(get_current_user), limit: int = Query(25, ge=1, le=100),
                         offset: int = Query(0, ge=0), include_total: bool = False, search: str | None = Query(None, max_length=200),
    sort_by: Literal["name", "sku", "current_stock", "inventory_value"] = "name", sort_order: Literal["asc", "desc"] = "asc",
    movement_offset: int = Query(0, ge=0), movement_limit: int = Query(25, ge=1, le=100)):
    return report_service.get_inventory_report(current_user, limit, offset, include_total, search, sort_by, sort_order, movement_offset, movement_limit)
