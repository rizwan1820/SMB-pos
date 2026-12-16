from app.services.pagination import paginate_query, collection_query, map_page
from app.models.product import Product
from importlib import import_module
from time import sleep
from sqlalchemy import func, select
from app.models.return_item import ReturnItem
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy.exc import DBAPIError, IntegrityError
from app.services.posting import begin_checkout, next_invoice_number
from app.auth.admin_policy import audit_admin

from app.services.stock_guard import lock_products, stock_after_lock
from app.database.tenant_context import tenant_session
from app.models.customer import Customer
from app.models.inventory_movement import InventoryMovement
from app.models.invoice import Invoice
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.payment import Payment
from app.schemas.order import CheckoutRequest


MONEY = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    """Round financial values to 2 decimal places."""
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)


def order_response(order, order_items=None, payment=None, invoice=None):
    response = {
        "id": order.id,
        "customer_id": order.customer_id,
        "subtotal": order.subtotal,
        "discount_amount": order.discount_amount,
        "tax_amount": order.tax_amount,
        "total_amount": order.total_amount,
        "status": order.status,
        "created_by": order.created_by,
        "created_at": order.created_at,
    }

    if order_items is not None:
        response["items"] = [
            {
                "id": item.id,
                "product_id": item.product_id,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "discount_amount": item.discount_amount,
                "tax_amount": item.tax_amount,
                "line_total": item.line_total,
            }
            for item in order_items
        ]

    if payment is not None:
        response["payment"] = {
            "id": payment.id,
            "method": payment.method,
            "amount": payment.amount,
            "status": payment.status,
            "reference": payment.reference,
            "created_at": payment.created_at,
        }

    if invoice is not None:
        response["invoice"] = {
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "invoice_date": invoice.invoice_date,
        }

    return response


def get_orders(current_user, limit=25, offset=0, include_total=False, search=None, sort_by="created_at", sort_order="desc"):
    db = tenant_session(current_user)
    try:
        query = (db.query(Order, Invoice, Customer.name)
                 .outerjoin(Invoice, (Invoice.order_id == Order.id) & (Invoice.business_id == Order.business_id))
                 .outerjoin(Customer, (Customer.id == Order.customer_id) & (Customer.business_id == Order.business_id))
                 .filter(Order.business_id == current_user.business_id))
        query = collection_query(query, columns={"created_at": Order.created_at, "total_amount": Order.total_amount,
                                                 "status": Order.status}, sort_by=sort_by, sort_order=sort_order,
                                 searches=(Order.id, Invoice.invoice_number, Customer.name, Order.status), search=search)
        page = paginate_query(query.order_by(Order.id), limit=limit, offset=offset, include_total=include_total)
        return map_page(page, lambda row: dict(order_response(row[0], invoice=row[1]), customer_name=row[2]))
    finally:
        db.close()


def get_order(order_id, current_user):
    db = tenant_session(current_user)

    try:
        header = (
            db.query(Order, Customer.name)
            .outerjoin(Customer, (Customer.id == Order.customer_id) & (Customer.business_id == Order.business_id))
            .filter(
                Order.id == order_id,
                Order.business_id == current_user.business_id,
            )
            .first()
        )

        if not header:
            raise HTTPException(
                status_code=404,
                detail="Order not found",
            )

        order, customer_name = header
        return_model = import_module("app.models.return").Return
        returned = (select(func.sum(ReturnItem.quantity))
                    .join(return_model, return_model.id == ReturnItem.return_id)
                    .where(ReturnItem.order_item_id == OrderItem.id,
                           ReturnItem.business_id == current_user.business_id,
                           return_model.business_id == current_user.business_id,
                           return_model.order_id == order.id, return_model.status == "completed")
                    .correlate(OrderItem).scalar_subquery())
        order_items = (
            db.query(OrderItem, Product.name, returned)
            .outerjoin(Product, (Product.id == OrderItem.product_id) & (Product.business_id == OrderItem.business_id))
            .filter(OrderItem.order_id == order.id, OrderItem.business_id == current_user.business_id)
            .all()
        )

        payment = (
            db.query(Payment)
            .filter(
                Payment.order_id == order.id,
                Payment.business_id == current_user.business_id,
            )
            .first()
        )

        invoice = (
            db.query(Invoice)
            .filter(
                Invoice.order_id == order.id,
                Invoice.business_id == current_user.business_id,
            )
            .first()
        )

        result = order_response(order, [item for item, _, _ in order_items], payment, invoice)
        result["customer_name"] = customer_name
        for line, (_, name, returned_quantity) in zip(result["items"], order_items):
            line["returned_quantity"] = returned_quantity or Decimal(0)
            line["product_name"] = name
        return result

    finally:
        db.close()


def checkout(checkout_data: CheckoutRequest, current_user, request_key):
    for attempt in range(3):
        try:
            return _checkout_once(checkout_data, current_user, request_key)
        except DBAPIError as exc:
            if getattr(exc.orig, "sqlstate", None) not in {"40001", "40P01"} or attempt == 2:
                raise
            sleep(0.025 * (2 ** attempt))


def _checkout_once(checkout_data: CheckoutRequest, current_user, request_key):
    db = tenant_session(current_user)

    try:
        claim, replay, prefix = begin_checkout(db, current_user, request_key, checkout_data)
        if replay is not None:
            return replay
        # ---------------------------------------------------------
        # 1. Validate optional customer
        # ---------------------------------------------------------
        if checkout_data.customer_id:
            customer = (
                db.query(Customer)
                .filter(
                    Customer.id == checkout_data.customer_id,
                    Customer.business_id == current_user.business_id,
                    Customer.status != "archived",
                )
                .with_for_update(read=True)
                .first()
            )

            if not customer:
                raise HTTPException(
                    status_code=404,
                    detail="Customer not found",
                )

        # ---------------------------------------------------------
        # 2. Combine duplicate products from the request
        # ---------------------------------------------------------
        requested_quantities = {}

        for item in checkout_data.items:
            quantity = Decimal(str(item.quantity))

            if item.product_id in requested_quantities:
                requested_quantities[item.product_id] += quantity
            else:
                requested_quantities[item.product_id] = quantity

        # ---------------------------------------------------------
        # 3. Validate products, stock and trusted prices
        # ---------------------------------------------------------
        subtotal = Decimal("0.00")
        prepared_items = []

        # Sort IDs so concurrent checkouts lock products consistently.
        product_ids = sorted(
            requested_quantities.keys(),
            key=str,
        )

        products = lock_products(db, current_user.business_id, product_ids)
        if any(product.status == "archived" for product in products.values()):
            raise HTTPException(status_code=404, detail="Product not found")
        balances = stock_after_lock(db, current_user.business_id, products)
        for product_id in product_ids:
            quantity = requested_quantities[product_id]
            product = products[product_id]
            current_stock = balances[product_id]

            if current_stock < quantity:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Insufficient stock for {product.name}. "
                        f"Available: {current_stock}"
                    ),
                )

            unit_price = Decimal(str(product.selling_price))
            tax_rate = Decimal(str(product.tax_rate))

            line_subtotal = money(unit_price * quantity)

            subtotal += line_subtotal

            prepared_items.append(
                {
                    "product": product,
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "tax_rate": tax_rate,
                    "line_subtotal": line_subtotal,
                }
            )

        subtotal = money(subtotal)

        # ---------------------------------------------------------
        # 4. Validate order-level discount
        # ---------------------------------------------------------
        discount_amount = money(
            Decimal(str(checkout_data.discount_amount))
        )

        if discount_amount > subtotal:
            raise HTTPException(
                status_code=400,
                detail="Discount cannot exceed subtotal",
            )

        # ---------------------------------------------------------
        # 5. Allocate discount and calculate tax
        # ---------------------------------------------------------
        tax_amount = Decimal("0.00")
        calculated_items = []

        allocated_discount = Decimal("0.00")

        for index, item in enumerate(prepared_items):
            line_subtotal = item["line_subtotal"]

            # Allocate the order discount proportionally.
            if subtotal > 0 and discount_amount > 0:
                if index == len(prepared_items) - 1:
                    # Give the last line any rounding remainder.
                    line_discount = money(
                        discount_amount - allocated_discount
                    )
                else:
                    ratio = line_subtotal / subtotal
                    line_discount = money(
                        discount_amount * ratio
                    )
                    allocated_discount += line_discount
            else:
                line_discount = Decimal("0.00")

            taxable_amount = money(
                line_subtotal - line_discount
            )

            line_tax = money(
                taxable_amount
                * item["tax_rate"]
                / Decimal("100")
            )

            line_total = money(
                taxable_amount + line_tax
            )

            tax_amount += line_tax

            calculated_items.append(
                {
                    **item,
                    "discount_amount": line_discount,
                    "tax_amount": line_tax,
                    "line_total": line_total,
                }
            )

        tax_amount = money(tax_amount)

        total_amount = money(
            subtotal
            - discount_amount
            + tax_amount
        )

        # ---------------------------------------------------------
        # 6. Create the Order
        # ---------------------------------------------------------
        invoice_number = next_invoice_number(db, current_user.business_id, prefix)
        order = Order(
            business_id=current_user.business_id,
            customer_id=checkout_data.customer_id,
            subtotal=subtotal,
            discount_amount=discount_amount,
            tax_amount=tax_amount,
            total_amount=total_amount,
            status="completed",
            created_by=current_user.id,
        )

        db.add(order)

        # Flush sends INSERT to DB without committing.
        # We need order.id for order_items/payment/movements.
        db.flush()

        # ---------------------------------------------------------
        # 7. Create Invoice
        # ---------------------------------------------------------
        invoice = Invoice(
            business_id=current_user.business_id,
            order_id=order.id,
            invoice_number=invoice_number,
        )

        db.add(invoice)

        # ---------------------------------------------------------
        # 8. Create Order Items
        # ---------------------------------------------------------
        order_items = []

        for item in calculated_items:
            order_item = OrderItem(
                business_id=current_user.business_id,
                order_id=order.id,
                product_id=item["product"].id,
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                discount_amount=item["discount_amount"],
                tax_amount=item["tax_amount"],
                line_total=item["line_total"],
            )

            db.add(order_item)
            order_items.append(order_item)

        # ---------------------------------------------------------
        # 9. Create Payment
        # ---------------------------------------------------------
        payment_method = checkout_data.payment_method

        if hasattr(payment_method, "value"):
            payment_method = payment_method.value

        payment = Payment(
            order_id=order.id,
            business_id=current_user.business_id,
            method=payment_method,
            amount=total_amount,
            status="completed",
            reference=checkout_data.payment_reference,
        )

        db.add(payment)

        # ---------------------------------------------------------
        # 10. Create negative inventory SALE movements
        # ---------------------------------------------------------
        for item in calculated_items:
            movement = InventoryMovement(
                business_id=current_user.business_id,
                product_id=item["product"].id,
                movement_type="sale",
                quantity=-item["quantity"],
                reference=str(order.id),
                notes=f"Sale for order {order.id}",
                created_by=current_user.id,
            )

            db.add(movement)

        # ---------------------------------------------------------
        # 11. COMMIT EVERYTHING TOGETHER
        # ---------------------------------------------------------
        db.flush()
        receipt = {
            "message": "Checkout completed successfully",
            "order_id": order.id,
            "invoice_id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "subtotal": order.subtotal,
            "discount_amount": order.discount_amount,
            "tax_amount": order.tax_amount,
            "total_amount": order.total_amount,
            "payment": {
                "method": payment.method,
                "amount": payment.amount,
                "status": payment.status,
            },
            "items": [
                {
                    "product_id": item["product"].id,
                    "product_name": item["product"].name,
                    "quantity": item["quantity"],
                    "unit_price": item["unit_price"],
                    "discount_amount": item["discount_amount"],
                    "tax_amount": item["tax_amount"],
                    "line_total": item["line_total"],
                }
                for item in calculated_items
            ],
        }

        result = jsonable_encoder(receipt, custom_encoder={Decimal: str})
        claim.order_id = order.id
        claim.result = result
        audit_admin(db, current_user, "checkout.posted", order.id, {"invoice_number": invoice_number})
        db.commit()
        return result

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Checkout could not be completed",
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
