from sqlalchemy import literal
from importlib import import_module

from fastapi import HTTPException
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError

from app.database.tenant_context import tenant_session
from app.models.customer import Customer
from app.models.invoice import Invoice
from app.models.order import Order
from app.models.payment import Payment
from app.models.refund import Refund
from app.services.pagination import paginate_query, collection_query


Return = import_module("app.models.return").Return


def create_customer(customer, current_user):
    db = tenant_session(current_user)

    try:
        new_customer = Customer(
            business_id=current_user.business_id,
            name=customer.name,
            phone=customer.phone,
            email=customer.email,
            address=customer.address,
            customer_type=customer.customer_type,
            notes=customer.notes
        )

        db.add(new_customer)
        db.commit()
        db.refresh(new_customer)

        return new_customer

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid customer data"
        )

    finally:
        db.close()


def get_customers_for_business(current_user, search=None, limit=25, offset=0, active_only=False):
    with tenant_session(current_user) as db:
        return customers_in_transaction(
            db, current_user, search=search, limit=limit, offset=offset, active_only=active_only
        )


def customers_in_transaction(
    db, current_user, search=None, limit=25, offset=0,
    active_only=False, include_total=False,
    sort_by="name", sort_order="asc"
):
    business_id = current_user.business_id
    query = db.query(Customer).filter(Customer.business_id == business_id)

    if active_only:
        query = query.filter(Customer.status != "archived")
    if search:
        search_value = f"%{search}%"
        query = query.filter(
            or_(
                Customer.name.ilike(search_value),
                Customer.phone.ilike(search_value),
                Customer.email.ilike(search_value)
            )
        )

    if limit is None:
        if include_total:
            raise ValueError("Pagination requires a limit")
        return query.all()

    sort_columns = {
        "name": Customer.name,
        "phone": Customer.phone,
        "email": Customer.email,
        "customer_type": Customer.customer_type,
        "status": Customer.status,
    }

    if sort_by not in sort_columns or sort_order not in ("asc", "desc"):
        raise ValueError("Invalid customer sorting")

    column = sort_columns[sort_by]
    ordering = column.desc() if sort_order == "desc" else column.asc()

    query = query.order_by(ordering.nullslast(), Customer.id)

    return paginate_query(
        query, limit=limit, offset=offset, include_total=include_total
    )


def get_customer(customer_id, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        customer = (
            db.query(Customer)
            .filter(
                Customer.id == customer_id,
                Customer.business_id == business_id
            )
            .first()
        )

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        return customer

    finally:
        db.close()


def get_customer_profile(customer_id, current_user, limit=25, order_offset=0, return_offset=0, include_total=False, search=None, sort_by="created_at", sort_order="desc"):
    db = tenant_session(current_user)

    try:
        customer = (
            db.query(Customer)
            .filter(
                Customer.id == customer_id,
                Customer.business_id == current_user.business_id
            )
            .first()
        )

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        summary = (
            db.query(
                func.count(Order.id).label("total_orders"),
                func.coalesce(func.sum(Order.total_amount), 0).label(
                    "total_spend"
                ),
                func.max(Order.created_at).label("last_purchase_date")
            )
            .filter(
                Order.business_id == current_user.business_id,
                Order.customer_id == customer.id,
                Order.status == "completed"
            )
            .one()
        )

        order_query = (
            db.query(
                Order,
                (literal(None) if include_total else Payment.method).label("payment_method"),
                (literal(None) if include_total else Payment.status).label("payment_status"),
                Invoice.id.label("invoice_id"),
                Invoice.invoice_number.label("invoice_number"),
            )
            .outerjoin(
                Invoice,
                (Invoice.order_id == Order.id)
                & (Invoice.business_id == current_user.business_id),
            )
            .filter(
                Order.business_id == current_user.business_id,
                Order.customer_id == customer.id,
            )
        )
        if not include_total:
            order_query = order_query.outerjoin(Payment, (Payment.order_id == Order.id) & (Payment.business_id == current_user.business_id))
        order_query = collection_query(order_query, columns={"created_at": Order.created_at, "total_amount": Order.total_amount},
                                       sort_by=sort_by, sort_order=sort_order, search=search, searches=(Order.id, Invoice.invoice_number, Order.status))
        order_page = paginate_query(order_query.order_by(Order.id.desc()), limit=limit, offset=order_offset, include_total=include_total)
        order_rows = order_page["items"] if include_total else order_page
        payments_by_order = {row[0].id: [] for row in order_rows}
        if include_total and payments_by_order:
            for payment in db.query(Payment).filter(Payment.business_id == current_user.business_id, Payment.order_id.in_(payments_by_order)).order_by(Payment.created_at, Payment.id).all():
                payments_by_order[payment.order_id].append({"id": payment.id, "method": payment.method, "status": payment.status})

        return_query = (
            db.query(
                Return,
                Refund.method.label("refund_method"),
                Refund.status.label("refund_status"),
                Refund.reference.label("refund_reference"),
                Refund.amount.label("refund_amount"),
            )
            .join(
                Order,
                (Order.id == Return.order_id)
                & (Order.business_id == current_user.business_id),
            )
            .outerjoin(
                Refund,
                (Refund.return_id == Return.id)
                & (Refund.business_id == current_user.business_id),
            )
            .filter(
                Return.business_id == current_user.business_id,
                Order.customer_id == customer.id,
            )
        )
        return_query = collection_query(return_query, columns={"created_at": Return.created_at, "total_amount": Return.total_refund_amount},
                                        sort_by=sort_by, sort_order=sort_order, search=search, searches=(Return.id, Return.reason))
        return_page = paginate_query(return_query.order_by(Return.id.desc()), limit=limit, offset=return_offset, include_total=include_total)
        return_rows = return_page["items"] if include_total else return_page

        return {
            **({"order_pagination": {key: order_page[key] for key in ("total", "limit", "offset")},
                "return_pagination": {key: return_page[key] for key in ("total", "limit", "offset")}} if include_total else {}),
            "customer": {
                "id": customer.id,
                "name": customer.name,
                "phone": customer.phone,
                "email": customer.email,
                "address": customer.address,
                "customer_type": customer.customer_type,
                "notes": customer.notes,
                "status": customer.status,
            },
            "summary": {
                "total_orders": summary.total_orders,
                "total_spend": summary.total_spend,
                "last_purchase_date": summary.last_purchase_date,
            },
            "orders": [
                {
                    "order_id": order.id,
                    "created_at": order.created_at,
                    "status": order.status,
                    "subtotal": order.subtotal,
                    "discount_amount": order.discount_amount,
                    "tax_amount": order.tax_amount,
                    "total_amount": order.total_amount,
                    **({"payments": payments_by_order[order.id]} if include_total else {
                        "payment_method": payment_method, "payment_status": payment_status}),
                    "invoice_id": invoice_id,
                    "invoice_number": invoice_number,
                }
                for (
                    order,
                    payment_method,
                    payment_status,
                    invoice_id,
                    invoice_number,
                ) in order_rows
            ],
            "returns": [
                {
                    "return_id": return_record.id,
                    "order_id": return_record.order_id,
                    "created_at": return_record.created_at,
                    "reason": return_record.reason,
                    "status": return_record.status,
                    "restock": return_record.restock,
                    "total_refund_amount": return_record.total_refund_amount,
                    "refund_method": refund_method,
                    "refund_status": refund_status,
                    "refund_reference": refund_reference,
                    "refund_amount": refund_amount,
                }
                for (
                    return_record,
                    refund_method,
                    refund_status,
                    refund_reference,
                    refund_amount,
                ) in return_rows
            ],
        }

    finally:
        db.close()


def update_customer(customer_id, customer_update, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        customer = (
            db.query(Customer)
            .filter(
                Customer.id == customer_id,
                Customer.business_id == business_id
            )
            .first()
        )

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        updates = customer_update.model_dump(exclude_unset=True)

        for field, value in updates.items():
            setattr(customer, field, value)

        db.commit()
        db.refresh(customer)

        return customer

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid customer data"
        )

    finally:
        db.close()


def archive_customer(customer_id, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        customer = (
            db.query(Customer)
            .filter(
                Customer.id == customer_id,
                Customer.business_id == business_id
            )
            .first()
        )

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        customer.status = "archived"

        db.commit()
        db.refresh(customer)

        return customer

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid customer data"
        )

    finally:
        db.close()
