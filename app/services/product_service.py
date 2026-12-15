from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.database.tenant_context import tenant_session
from app.models.category import Category
from app.models.product import Product
from app.models.product_supplier import ProductSupplier
from app.models.supplier import Supplier
from app.services.pagination import paginate_query


def get_products_for_business(
    current_user,
    search=None,
    category_id=None,
    status=None, limit=25, offset=0
):
    with tenant_session(current_user) as db:
        return products_in_transaction(
            db, current_user, search=search, category_id=category_id, status=status, limit=limit, offset=offset
        )


def products_in_transaction(
    db, current_user,
    search=None,
    category_id=None,
    status=None, limit=25, offset=0,
    include_total=False, sort_by="name", sort_order="asc", barcode_priority=False
):
    business_id = current_user.business_id
    query = db.query(Product).filter(Product.business_id == business_id)

    if search:
        search_value = f"%{search}%"
        query = query.filter(
            or_(
                Product.name.ilike(search_value),
                Product.sku.ilike(search_value),
                Product.barcode == search
            )
        )

    if category_id:
        query = query.filter(Product.category_id == category_id)

    if status:
        query = query.filter(Product.status == status)

    if limit is None:
        if include_total:
            raise ValueError("Pagination requires a limit")
        return query.all()

    sort_columns = {
        "name": Product.name,
        "sku": Product.sku,
        "cost_price": Product.cost_price,
        "selling_price": Product.selling_price,
        "status": Product.status,
    }

    if sort_by not in sort_columns or sort_order not in ("asc", "desc"):
        raise ValueError("Invalid product sorting")

    column = sort_columns[sort_by]
    ordering = column.desc() if sort_order == "desc" else column.asc()

    if search and (not include_total or barcode_priority):
        query = query.order_by((Product.barcode == search).desc().nullslast())

    query = query.order_by(ordering.nullslast(), Product.id)

    return paginate_query(
        query, limit=limit, offset=offset, include_total=include_total
    )


def create_product(product, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        category = (
            db.query(Category)
            .filter(
                Category.id == product.category_id,
                Category.business_id == business_id
            )
            .first()
        )

        if not category:
            raise HTTPException(
                status_code=404,
                detail="Category not found"
            )

        new_product = Product(
            business_id=business_id,
            category_id=product.category_id,
            name=product.name,
            sku=product.sku,
            barcode=product.barcode,
            cost_price=product.cost_price,
            selling_price=product.selling_price,
            tax_rate=product.tax_rate,
            low_stock_threshold=product.low_stock_threshold
        )

        db.add(new_product)
        db.commit()
        db.refresh(new_product)

        return new_product

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid product data"
        )

    finally:
        db.close()


def update_product(product_id, product_update, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        product = (
            db.query(Product)
            .filter(
                Product.id == product_id,
                Product.business_id == business_id
            )
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        updates = product_update.model_dump(exclude_unset=True)

        if "category_id" in updates:
            category = (
                db.query(Category)
                .filter(
                    Category.id == updates["category_id"],
                    Category.business_id == business_id
                )
                .first()
            )

            if not category:
                raise HTTPException(
                    status_code=404,
                    detail="Category not found"
                )

        for field, value in updates.items():
            setattr(product, field, value)

        db.commit()
        db.refresh(product)

        return product

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid product data"
        )

    finally:
        db.close()


def archive_product(product_id, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        product = (
            db.query(Product)
            .filter(
                Product.id == product_id,
                Product.business_id == business_id
            )
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        product.status = "archived"

        db.commit()
        db.refresh(product)

        return product

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid product data"
        )

    finally:
        db.close()


def assign_supplier_to_product(product_id, supplier_id, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        product = (
            db.query(Product)
            .filter(
                Product.id == product_id,
                Product.business_id == business_id
            )
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        supplier = (
            db.query(Supplier)
            .filter(
                Supplier.id == supplier_id,
                Supplier.business_id == business_id
            )
            .first()
        )

        if not supplier:
            raise HTTPException(
                status_code=404,
                detail="Supplier not found"
            )

        existing_link = db.get(
            ProductSupplier,
            {
                "product_id": product_id,
                "supplier_id": supplier_id
            }
        )

        if existing_link:
            raise HTTPException(
                status_code=400,
                detail="Supplier already assigned to product"
            )

        product_supplier = ProductSupplier(
            business_id=business_id,
            product_id=product_id,
            supplier_id=supplier_id
        )

        db.add(product_supplier)
        db.commit()
        db.refresh(product_supplier)

        return product_supplier

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid product supplier data"
        )

    finally:
        db.close()


def get_suppliers_for_product(product_id, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        product = (
            db.query(Product)
            .filter(
                Product.id == product_id,
                Product.business_id == business_id
            )
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        return (
            db.query(Supplier)
            .join(
                ProductSupplier,
                ProductSupplier.supplier_id == Supplier.id
            )
            .filter(
                ProductSupplier.product_id == product_id,
                Supplier.business_id == business_id
            )
            .all()
        )

    finally:
        db.close()
