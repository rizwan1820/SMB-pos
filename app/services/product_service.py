from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.database.tenant_context import tenant_session
from app.models.category import Category
from app.models.product import Product
from app.models.product_supplier import ProductSupplier
from app.models.supplier import Supplier
from app.services.pagination import paginate_query
from app.services.product_sku import (
    MAX_SKU_ATTEMPTS,
    next_product_sku,
    recover_product_sku,
)
from sqlalchemy import select
from app.models.business import Business
from app.models.profile import Profile
from app.models.role_permission import RolePermission
from app.models.permission import Permission


def authorize_product_mutation(db, actor, permission):
    if actor.is_platform_admin:
        raise HTTPException(403, "Permission denied")

    if getattr(actor, "session_epoch", None) is None:
        raise HTTPException(401, "Session unavailable")

    business = db.execute(
        select(Business.id)
        .where(
            Business.id == actor.business_id,
            Business.status == "active",
        )
        .with_for_update(read=True)
    ).scalar_one_or_none()

    if business is None:
        raise HTTPException(403, "Business unavailable")

    allowed = db.execute(
        select(Profile.id)
        .join(RolePermission, RolePermission.role_id == Profile.role_id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            Profile.id == actor.id,
            Profile.business_id == actor.business_id,
            Profile.status == "active",
            Profile.role_id == actor.role_id,
            Profile.session_epoch == actor.session_epoch,
            Profile.is_platform_admin.is_(False),
            RolePermission.business_id == actor.business_id,
            Permission.name == permission,
        )
    ).first()

    if allowed is None:
        raise HTTPException(403, "Permission denied")



def is_sku_conflict(error):
    original = error.orig
    return (
        getattr(original, "sqlstate", None) == "23505"
        and getattr(getattr(original, "diag", None), "constraint_name", None)
        == "uq_products_business_normalized_sku"
    )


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
        authorize_product_mutation(db, current_user, "products.create")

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

        automatic = product.sku is None
        attempts = MAX_SKU_ATTEMPTS if automatic else 1

        for attempt in range(attempts):
            sku = (
                (
                    next_product_sku(db, business_id)
                    if attempt == 0
                    else recover_product_sku(db, business_id)
                )
                if automatic else product.sku
            )
            try:
                with db.begin_nested():
                    new_product = Product(
                        business_id=business_id,
                        category_id=product.category_id,
                        name=product.name,
                        sku=sku,
                        barcode=product.barcode,
                        cost_price=product.cost_price,
                        selling_price=product.selling_price,
                        tax_rate=product.tax_rate,
                        low_stock_threshold=product.low_stock_threshold
                    )
                    db.add(new_product)
                    db.flush()
                break
            except IntegrityError as error:
                if automatic and is_sku_conflict(error):
                    continue
                raise
        else:
            raise HTTPException(
                status_code=409,
                detail="Automatic SKU allocation unavailable"
            )

        # INSERT RETURNING already hydrated generated fields during flush.
        # Detach before commit so serialization cannot open a second transaction.
        db.expunge(new_product)
        db.commit()

        return new_product

    except IntegrityError as error:
        db.rollback()
        if is_sku_conflict(error):
            raise HTTPException(
                status_code=409,
                detail="SKU already exists in this business"
            ) from None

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
        authorize_product_mutation(db, current_user, "products.update")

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

    except IntegrityError as error:
        db.rollback()
        if is_sku_conflict(error):
            raise HTTPException(
                status_code=409,
                detail="SKU already exists in this business"
            ) from None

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
        authorize_product_mutation(db, current_user, "products.update")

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
        authorize_product_mutation(db, current_user, "products.update")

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
