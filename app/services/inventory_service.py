from fastapi import HTTPException
from sqlalchemy import func, insert
from sqlalchemy.exc import IntegrityError

from app.services.stock_guard import lock_products, stock_after_lock
from app.database.tenant_context import tenant_session
from app.models.inventory_movement import InventoryMovement
from app.models.product import Product


STOCK_DECREASE_TYPES = {"adjustment_out", "damaged", "lost"}


def _post_movement(db, **values):
    movement = db.scalars(insert(InventoryMovement).values(**values).returning(InventoryMovement)).one()
    db.expunge(movement)
    db.commit()
    return movement


def create_opening_stock(stock, current_user):
    db = tenant_session(current_user)

    try:
        lock_products(db, current_user.business_id, [stock.product_id])

        if stock.quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Opening stock quantity must be greater than 0"
            )

        return _post_movement(
            db,
            business_id=current_user.business_id,
            product_id=stock.product_id,
            movement_type="opening",
            quantity=stock.quantity,
            reference=stock.reference,
            notes=stock.notes,
            created_by=current_user.id
        )


    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid inventory data"
        )

    finally:
        db.close()


def receive_stock(stock, current_user):
    db = tenant_session(current_user)

    try:
        lock_products(db, current_user.business_id, [stock.product_id])

        if stock.quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Received quantity must be greater than 0"
            )

        return _post_movement(
            db,
            business_id=current_user.business_id,
            product_id=stock.product_id,
            movement_type="received",
            quantity=stock.quantity,
            reference=stock.reference,
            notes=stock.notes,
            created_by=current_user.id
        )


    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid inventory data"
        )

    finally:
        db.close()


def get_product_stock(product_id, current_user):
    db = tenant_session(current_user)

    try:
        row = (
            db.query(Product.id, func.coalesce(func.sum(InventoryMovement.quantity), 0))
            .outerjoin(InventoryMovement, (InventoryMovement.product_id == Product.id)
                       & (InventoryMovement.business_id == Product.business_id))
            .filter(Product.id == product_id, Product.business_id == current_user.business_id)
            .group_by(Product.id)
            .one_or_none()
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"product_id": row[0], "current_stock": row[1] or 0}

    finally:
        db.close()


def get_low_stock_products(current_user, limit=25, offset=0):
    db = tenant_session(current_user)

    try:
        stock_totals = (
            db.query(
                InventoryMovement.product_id.label("product_id"),
                func.sum(InventoryMovement.quantity).label("current_stock")
            )
            .filter(
                InventoryMovement.business_id == current_user.business_id
            )
            .group_by(InventoryMovement.product_id)
            .subquery()
        )

        current_stock = func.coalesce(stock_totals.c.current_stock, 0)

        products = (
            db.query(
                Product.id,
                Product.name,
                Product.sku,
                Product.low_stock_threshold,
                current_stock.label("current_stock")
            )
            .outerjoin(
                stock_totals,
                Product.id == stock_totals.c.product_id
            )
            .filter(
                Product.business_id == current_user.business_id,
                Product.status.not_ilike("archived"),
                current_stock <= Product.low_stock_threshold
            )
            .order_by(Product.name, Product.id).limit(limit).offset(offset)
            .all()
        )

        return [
            {
                "id": product.id,
                "name": product.name,
                "sku": product.sku,
                "current_stock": product.current_stock,
                "low_stock_threshold": product.low_stock_threshold
            }
            for product in products
        ]

    finally:
        db.close()


def adjust_stock(adjustment, current_user):
    db = tenant_session(current_user)

    try:
        products = lock_products(db, current_user.business_id, [adjustment.product_id])
        product = products[adjustment.product_id]

        if product.status == "archived":
            raise HTTPException(
                status_code=400,
                detail="Archived products cannot be adjusted"
            )

        if adjustment.adjustment_type in STOCK_DECREASE_TYPES:
            current_stock = stock_after_lock(db, current_user.business_id, products)[product.id]

            if current_stock - adjustment.quantity < 0:
                raise HTTPException(
                    status_code=400,
                    detail="Adjustment cannot reduce stock below 0"
                )

            signed_quantity = -adjustment.quantity
        else:
            signed_quantity = adjustment.quantity

        return _post_movement(
            db,
            business_id=current_user.business_id,
            product_id=adjustment.product_id,
            movement_type=adjustment.adjustment_type,
            quantity=signed_quantity,
            reference=adjustment.reference,
            notes=adjustment.notes,
            created_by=current_user.id
        )


    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid inventory adjustment"
        )

    finally:
        db.close()


def get_product_movements(product_id, current_user, limit=25, offset=0):
    db = tenant_session(current_user)

    try:
        product = (
            db.query(Product)
            .filter(
                Product.id == product_id,
                Product.business_id == current_user.business_id
            )
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        movements = (
            db.query(InventoryMovement)
            .filter(
                InventoryMovement.product_id == product_id,
                InventoryMovement.business_id == current_user.business_id
            )
            .order_by(InventoryMovement.created_at.desc(), InventoryMovement.id.desc()).limit(limit).offset(offset)
            .all()
        )

        return [
            {
                "movement_type": movement.movement_type,
                "quantity": movement.quantity,
                "reference": movement.reference,
                "notes": movement.notes,
                "created_by": movement.created_by,
                "created_at": movement.created_at
            }
            for movement in movements
        ]

    finally:
        db.close()
