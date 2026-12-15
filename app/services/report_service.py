from app.services.pagination import paginate_query, collection_query
from datetime import date, datetime, time, timezone
from decimal import Decimal
from importlib import import_module

from fastapi import HTTPException
from sqlalchemy import func, select, true

from app.database.tenant_context import tenant_session
from app.auth.permissions import DashboardPermissionDenied, has_permission
from app.models.customer import Customer
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.payment import Payment
from app.models.product import Product
from app.models.refund import Refund
from app.schemas.report import ReportRange


Return = import_module("app.models.return").Return


def decimal_value(value) -> Decimal:
    return Decimal(str(value or 0))


def day_start(value: date) -> datetime:
    return datetime.combine(value, time.min, tzinfo=timezone.utc)


def resolve_date_range(
    range_name: ReportRange,
    start_date: date | None,
    end_date: date | None,
) -> tuple[datetime, datetime]:
    today = datetime.now(timezone.utc).date()

    if range_name == ReportRange.today:
        start = today
        end = today
    elif range_name == ReportRange.yesterday:
        start = date.fromordinal(today.toordinal() - 1)
        end = start
    elif range_name == ReportRange.last_7_days:
        start = date.fromordinal(today.toordinal() - 6)
        end = today
    elif range_name == ReportRange.this_week:
        start = date.fromordinal(today.toordinal() - today.weekday())
        end = today
    elif range_name == ReportRange.this_month:
        start = today.replace(day=1)
        end = today
    elif range_name == ReportRange.this_year:
        start = today.replace(month=1, day=1)
        end = today
    elif range_name == ReportRange.custom:
        if start_date is None or end_date is None:
            raise HTTPException(
                status_code=400,
                detail="Custom range requires start_date and end_date",
            )

        if start_date > end_date:
            raise HTTPException(
                status_code=400,
                detail="start_date cannot be after end_date",
            )

        start = start_date
        end = end_date
    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid report range",
        )

    end_exclusive = date.fromordinal(end.toordinal() + 1)

    return day_start(start), day_start(end_exclusive)


def date_filtered(query, column, start_at: datetime, end_at: datetime):
    return query.filter(
        column >= start_at,
        column < end_at,
    )


def utc_day(column):
    return func.date_trunc("day", func.timezone("UTC", column))


def completed_orders_query(db, business_id, start_at, end_at):
    query = db.query(Order).filter(
        Order.business_id == business_id,
        Order.status == "completed",
    )

    return date_filtered(query, Order.created_at, start_at, end_at)


def completed_refunds_query(db, business_id, start_at, end_at):
    query = db.query(Refund).filter(
        Refund.business_id == business_id,
        Refund.status == "completed",
    )

    return date_filtered(query, Refund.created_at, start_at, end_at)


def low_stock_query(db, business_id):
    stock_totals = (
        db.query(
            InventoryMovement.product_id.label("product_id"),
            func.sum(InventoryMovement.quantity).label("current_stock"),
        )
        .filter(InventoryMovement.business_id == business_id)
        .group_by(InventoryMovement.product_id)
        .subquery()
    )

    current_stock = func.coalesce(stock_totals.c.current_stock, 0)

    return (
        db.query(
            Product.id,
            Product.name,
            Product.sku,
            Product.low_stock_threshold,
            current_stock.label("current_stock"),
        )
        .outerjoin(stock_totals, Product.id == stock_totals.c.product_id)
        .filter(
            Product.business_id == business_id,
            Product.status.not_ilike("archived"),
            current_stock <= Product.low_stock_threshold,
        )
    )


def get_dashboard(range_name, start_date, end_date, current_user):
    with tenant_session(current_user) as db:
        return dashboard_in_transaction(db, range_name, start_date, end_date, current_user)


def dashboard_in_transaction(db, range_name, start_date, end_date, current_user):
    if not has_permission(db, current_user, "report.dashboard"):
        raise DashboardPermissionDenied()
    start_at, end_at = resolve_date_range(
        range_name,
        start_date,
        end_date,
    )

    sales = (
        completed_orders_query(
            db,
            current_user.business_id,
            start_at,
            end_at,
        )
        .with_entities(
            func.coalesce(func.sum(Order.total_amount), 0).label("total_sales"),
            func.count(Order.id).label("order_count"),
        )
        .subquery()
    )

    refunds = completed_refunds_query(
        db,
        current_user.business_id,
        start_at,
        end_at,
    ).with_entities(func.coalesce(func.sum(Refund.amount), 0)).scalar_subquery()

    products = (
        db.query(func.coalesce(func.sum(OrderItem.quantity), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .filter(
            Order.business_id == current_user.business_id,
            Order.status == "completed",
            Order.created_at >= start_at,
            Order.created_at < end_at,
        )
        .scalar_subquery()
    )
    low_stock = low_stock_query(db, current_user.business_id).subquery()
    # Independent scalar aggregates avoid row multiplication between items,
    # refunds and stock. Preserve every existing tenant/status/date predicate.
    row = db.execute(select(
        sales.c.total_sales,
        sales.c.order_count,
        refunds.label("total_refunds"),
        products.label("products_sold"),
        select(func.count()).select_from(low_stock).scalar_subquery().label("low_stock_count"),
    )).one()
    total_sales = decimal_value(row.total_sales)
    order_count = row.order_count
    total_refunds = decimal_value(row.total_refunds)
    average_order_value = (
        total_sales / Decimal(order_count)
        if order_count
        else Decimal("0.00")
    )

    return {
        "total_sales": total_sales,
        "order_count": order_count,
        "total_refunds": total_refunds,
        "net_sales": total_sales - total_refunds,
        "products_sold": decimal_value(row.products_sold),
        "average_order_value": average_order_value,
        "low_stock_count": row.low_stock_count,
    }

def get_sales_report(range_name, start_date, end_date, current_user, limit=25, offset=0, include_total=False, search=None, sort_by=None, sort_order="asc"):
    db = tenant_session(current_user)

    try:
        start_at, end_at = resolve_date_range(
            range_name,
            start_date,
            end_date,
        )

        order_day = utc_day(Order.created_at).label("date")
        sales_over_time = (
            completed_orders_query(
                db,
                current_user.business_id,
                start_at,
                end_at,
            )
            .with_entities(
                order_day,
                func.coalesce(func.sum(Order.total_amount), 0).label(
                    "total_sales"
                ),
                func.count(Order.id).label("order_count"),
            )
            .group_by(order_day)
            .order_by(order_day)
            .all()
        )

        payment_methods = (
            date_filtered(
                db.query(
                    Payment.method,
                    func.count(Payment.id).label("count"),
                    func.coalesce(func.sum(Payment.amount), 0).label("amount"),
                ).filter(
                    Payment.business_id == current_user.business_id,
                    Payment.status == "completed",
                ),
                Payment.created_at,
                start_at,
                end_at,
            )
            .group_by(Payment.method)
            .order_by(Payment.method)
            .all()
        )

        query = (
            completed_orders_query(
                db,
                current_user.business_id,
                start_at,
                end_at,
            )
            .with_entities(
                Order.id,
                Order.created_at,
                Order.total_amount,
                Order.status,
            )
        )
        query = collection_query(query, columns={"created_at": Order.created_at, "total_amount": Order.total_amount},
                                 sort_by=sort_by or "created_at", sort_order=sort_order if include_total else "desc",
                                 search=search, searches=(Order.id, Order.status))
        page = paginate_query(query.order_by(Order.id), limit=limit, offset=offset, include_total=include_total)
        order_totals = page["items"] if include_total else page

        return {
            **({"pagination": {key: page[key] for key in ("total", "limit", "offset")}} if include_total else {}),
            "sales_over_time": [
                {
                    "date": row.date.date().isoformat(),
                    "total_sales": row.total_sales,
                    "order_count": row.order_count,
                }
                for row in sales_over_time
            ],
            "payment_methods": [
                {
                    "method": row.method,
                    "count": row.count,
                    "amount": row.amount,
                }
                for row in payment_methods
            ],
            "order_totals": [
                {
                    "order_id": row.id,
                    "created_at": row.created_at,
                    "total_amount": row.total_amount,
                    "status": row.status,
                }
                for row in order_totals
            ],
        }

    finally:
        db.close()


def get_products_report(range_name, start_date, end_date, current_user, limit=25, offset=0, include_total=False, search=None, sort_by=None, sort_order="asc"):
    db = tenant_session(current_user)

    try:
        start_at, end_at = resolve_date_range(
            range_name,
            start_date,
            end_date,
        )

        base_filters = (
            Product.business_id == current_user.business_id,
            Order.business_id == current_user.business_id,
            Order.status == "completed",
            Order.created_at >= start_at,
            Order.created_at < end_at,
        )

        top_by_quantity = (
            db.query(
                Product.id.label("product_id"),
                Product.name,
                Product.sku,
                func.coalesce(func.sum(OrderItem.quantity), 0).label(
                    "quantity"
                ),
            )
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .filter(*base_filters)
            .group_by(Product.id, Product.name, Product.sku)
            .order_by(func.sum(OrderItem.quantity).desc())
            .limit(10)
            .all()
        )

        top_by_revenue = (
            db.query(
                Product.id.label("product_id"),
                Product.name,
                Product.sku,
                func.coalesce(func.sum(OrderItem.line_total), 0).label(
                    "revenue"
                ),
            )
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .filter(*base_filters)
            .group_by(Product.id, Product.name, Product.sku)
            .order_by(func.sum(OrderItem.line_total).desc())
            .limit(10)
            .all()
        )

        query = low_stock_query(db, current_user.business_id)
        query = collection_query(query, columns={"name": Product.name, "sku": Product.sku},
                                 sort_by=sort_by or "name", sort_order=sort_order,
                                 search=search, searches=(Product.name, Product.sku))
        page = paginate_query(query.order_by(Product.id), limit=limit, offset=offset, include_total=include_total)
        low_stock_products = page["items"] if include_total else page

        return {
            **({"pagination": {key: page[key] for key in ("total", "limit", "offset")}} if include_total else {}),
            "top_by_quantity": [
                {
                    "product_id": row.product_id,
                    "name": row.name,
                    "sku": row.sku,
                    "quantity": row.quantity,
                }
                for row in top_by_quantity
            ],
            "top_by_revenue": [
                {
                    "product_id": row.product_id,
                    "name": row.name,
                    "sku": row.sku,
                    "revenue": row.revenue,
                }
                for row in top_by_revenue
            ],
            "low_stock_products": [
                {
                    "product_id": row.id,
                    "name": row.name,
                    "sku": row.sku,
                    "current_stock": row.current_stock,
                    "low_stock_threshold": row.low_stock_threshold,
                }
                for row in low_stock_products
            ],
        }

    finally:
        db.close()


def get_customers_report(range_name, start_date, end_date, current_user):
    db = tenant_session(current_user)

    try:
        start_at, end_at = resolve_date_range(
            range_name,
            start_date,
            end_date,
        )

        base_filters = (
            Order.business_id == current_user.business_id,
            Order.status == "completed",
            Order.customer_id.isnot(None),
            Order.created_at >= start_at,
            Order.created_at < end_at,
            Customer.business_id == current_user.business_id,
        )

        top_customers_by_spend = (
            db.query(
                Customer.id.label("customer_id"),
                Customer.name,
                func.coalesce(func.sum(Order.total_amount), 0).label("spend"),
            )
            .join(Order, Order.customer_id == Customer.id)
            .filter(*base_filters)
            .group_by(Customer.id, Customer.name)
            .order_by(func.sum(Order.total_amount).desc())
            .limit(10)
            .all()
        )

        customer_order_counts = (
            db.query(
                Customer.id.label("customer_id"),
                Customer.name,
                func.count(Order.id).label("order_count"),
            )
            .join(Order, Order.customer_id == Customer.id)
            .filter(*base_filters)
            .group_by(Customer.id, Customer.name)
            .order_by(func.count(Order.id).desc())
            .limit(10)
            .all()
        )

        return {
            "top_customers_by_spend": [
                {
                    "customer_id": row.customer_id,
                    "name": row.name,
                    "spend": row.spend,
                }
                for row in top_customers_by_spend
            ],
            "customer_order_counts": [
                {
                    "customer_id": row.customer_id,
                    "name": row.name,
                    "order_count": row.order_count,
                }
                for row in customer_order_counts
            ],
        }

    finally:
        db.close()


def get_returns_report(range_name, start_date, end_date, current_user):
    db = tenant_session(current_user)

    try:
        start_at, end_at = resolve_date_range(
            range_name,
            start_date,
            end_date,
        )

        refund_total = completed_refunds_query(
            db,
            current_user.business_id,
            start_at,
            end_at,
        ).with_entities(func.coalesce(func.sum(Refund.amount), 0)).scalar()

        return_count = (
            date_filtered(
                db.query(func.count(Return.id)).filter(
                    Return.business_id == current_user.business_id,
                    Return.status == "completed",
                ),
                Return.created_at,
                start_at,
                end_at,
            ).scalar()
            or 0
        )

        return_day = utc_day(Return.created_at).label("date")

        daily_returns = (
            date_filtered(
                db.query(
                    return_day,
                    func.count(Return.id).label("return_count"),
                    func.coalesce(
                        func.sum(Return.total_refund_amount),
                        0,
                    ).label("refund_total"),
                ).filter(
                    Return.business_id == current_user.business_id,
                    Return.status == "completed",
                ),
                Return.created_at,
                start_at,
                end_at,
            )
            .group_by(return_day)
            .order_by(return_day)
            .all()
        )

        return {
            "refund_total": decimal_value(refund_total),
            "return_count": return_count,
            "daily": [
                {
                    "date": row.date.date().isoformat(),
                    "refund_total": row.refund_total,
                    "return_count": row.return_count,
                }
                for row in daily_returns
            ],
        }

    finally:
        db.close()


def get_inventory_report(current_user, limit=25, offset=0, include_total=False, search=None, sort_by="name", sort_order="asc", movement_offset=0, movement_limit=25):
    db = tenant_session(current_user)

    try:
        stock_totals = (
            db.query(
                InventoryMovement.product_id.label("product_id"),
                func.sum(InventoryMovement.quantity).label("current_stock"),
            )
            .filter(InventoryMovement.business_id == current_user.business_id)
            .group_by(InventoryMovement.product_id)
            .subquery()
        )

        current_stock = func.coalesce(stock_totals.c.current_stock, 0)
        line_value = current_stock * Product.cost_price

        catalog = (
            db.query(
                Product.id,
                Product.name,
                Product.sku,
                Product.low_stock_threshold,
                Product.status,
                Product.cost_price,
                current_stock.label("current_stock"),
                line_value.label("inventory_value"),
            )
            .outerjoin(stock_totals, Product.id == stock_totals.c.product_id)
            .filter(
                Product.business_id == current_user.business_id,
                Product.status.not_ilike("archived"),
            )
            .cte("catalog")
        )

        columns = {"name": catalog.c.name, "sku": catalog.c.sku, "current_stock": catalog.c.current_stock,
                   "inventory_value": catalog.c.inventory_value}
        if sort_by not in columns or sort_order not in {"asc", "desc"}:
            raise HTTPException(status_code=422, detail="Invalid inventory sort")
        column = columns[sort_by]
        filtered = select(catalog)
        if search and search.strip():
            from sqlalchemy import or_
            filtered = filtered.where(or_(catalog.c.name.ilike(f"%{search.strip()}%"), catalog.c.sku.ilike(f"%{search.strip()}%")))
        filtered_catalog = filtered.subquery()
        filtered_total = db.scalar(select(func.count()).select_from(filtered_catalog)) if include_total else None
        page = filtered.order_by(column.desc() if sort_order == "desc" else column.asc(), catalog.c.id).limit(limit).offset(offset).subquery()
        totals = select(func.sum(catalog.c.inventory_value).label("full_value"),
                        func.count().label("total_rows")).select_from(catalog).subquery()
        # Preserve totals even when the requested page is empty.
        rows = db.execute(select(page, totals.c.full_value, totals.c.total_rows)
                          .select_from(totals.outerjoin(page, true()))
                          .order_by(page.c[sort_by].desc() if sort_order == "desc" else page.c[sort_by].asc(), page.c.id)).all()
        inventory_rows = [row for row in rows if row.id is not None]

        movement_query = (
            db.query(
                InventoryMovement.created_at,
                Product.name.label("product_name"),
                Product.sku,
                InventoryMovement.movement_type,
                InventoryMovement.quantity,
                InventoryMovement.reference,
                InventoryMovement.notes,
            )
            .join(Product, Product.id == InventoryMovement.product_id)
            .filter(
                InventoryMovement.business_id == current_user.business_id,
                Product.business_id == current_user.business_id,
            )
            .order_by(InventoryMovement.created_at.desc(), InventoryMovement.id)
        )
        movement_page = paginate_query(movement_query, limit=movement_limit if include_total else 100,
                                       offset=movement_offset if include_total else 0, include_total=include_total)
        movement_rows = movement_page["items"] if include_total else movement_page

        total_inventory_value = decimal_value(rows[0].full_value or 0)
        return {
            **({"pagination": {"total": filtered_total, "limit": limit, "offset": offset},
                "movement_pagination": {key: movement_page[key] for key in ("total", "limit", "offset")}} if include_total else {}),
            "total_products": rows[0].total_rows,
            "current_inventory": [
                {
                    "product_id": row.id,
                    "name": row.name,
                    "sku": row.sku,
                    "current_stock": row.current_stock,
                    "low_stock_threshold": row.low_stock_threshold,
                    "status": row.status,
                }
                for row in inventory_rows
            ],
            "movement_history": [
                {
                    "date": row.created_at,
                    "product_name": row.product_name,
                    "sku": row.sku,
                    "movement_type": row.movement_type,
                    "quantity": row.quantity,
                    "reference": row.reference,
                    "notes": row.notes,
                }
                for row in movement_rows
            ],
            "inventory_value": {
                "total_inventory_value": total_inventory_value,
                "items": [
                    {
                        "product_id": row.id,
                        "name": row.name,
                        "sku": row.sku,
                        "current_stock": row.current_stock,
                        "cost_price": row.cost_price,
                        "inventory_value": row.inventory_value,
                    }
                    for row in inventory_rows
                ],
            },
        }

    finally:
        db.close()
