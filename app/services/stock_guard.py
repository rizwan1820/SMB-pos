"""Stock writer guards. The posting transaction owns locks until commit/rollback."""
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select

from app.models.inventory_movement import InventoryMovement
from app.models.product import Product


def lock_products(db, business_id: UUID, product_ids) -> dict[UUID, Product]:
    ids = set(product_ids)
    if not ids:
        return {}
    statement = (select(Product)
                 .where(Product.business_id == business_id, Product.id.in_(ids))
                 .order_by(Product.id)
                 .with_for_update()
                 .execution_options(populate_existing=True))
    products = {product.id: product for product in db.scalars(statement)}
    if products.keys() != ids:
        raise HTTPException(status_code=404, detail="Product not found")
    return products


def stock_after_lock(db, business_id: UUID, products: dict[UUID, Product]) -> dict[UUID, Decimal]:
    # A separate statement at READ COMMITTED sees stock posted while waiting for locks.
    statement = (select(InventoryMovement.product_id, func.sum(InventoryMovement.quantity))
                 .where(InventoryMovement.business_id == business_id,
                        InventoryMovement.product_id.in_(products.keys()))
                 .group_by(InventoryMovement.product_id))
    balances = dict(db.execute(statement).all())
    return {product_id: balances.get(product_id, Decimal(0)) for product_id in products}
