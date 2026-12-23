from fastapi import HTTPException
from sqlalchemy import or_, func
from sqlalchemy.exc import IntegrityError

from app.database.tenant_context import tenant_session
from app.models.category import Category
from app.models.catalogue import Brand, Unit, Size, Colour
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


def authorize_product_read(db, actor, permission):
    if not isinstance(permission, str) or not permission:
        raise HTTPException(403, "Permission denied")

    if actor.is_platform_admin:
        raise HTTPException(403, "Permission denied")

    if getattr(actor, "session_epoch", None) is None:
        raise HTTPException(401, "Session unavailable")

    allowed = db.execute(
        select(Profile.id)
        .join(Business, Business.id == Profile.business_id)
        .join(RolePermission, RolePermission.role_id == Profile.role_id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            Business.id == actor.business_id,
            Business.status == "active",
            Profile.id == actor.id,
            Profile.business_id == actor.business_id,
            Profile.status == "active",
            Profile.role_id == actor.role_id,
            Profile.session_epoch == actor.session_epoch,
            Profile.is_platform_admin.is_(False),
            RolePermission.business_id == actor.business_id,
            Permission.name == permission,
        )
        .limit(1)
    ).first()

    if allowed is None:
        raise HTTPException(403, "Permission denied")


def authorize_product_mutation(db, actor, permission):
    permissions = {permission} if isinstance(permission, str) else set(permission)
    if not permissions:
        raise HTTPException(403, "Permission denied")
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
            Permission.name.in_(permissions),
        )
        .group_by(Profile.id)
        .having(func.count(func.distinct(Permission.name)) == len(permissions))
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


PRODUCT_ATTRIBUTES = {
    "category_id": Category,
    "brand_id": Brand,
    "unit_id": Unit,
    "size_id": Size,
    "colour_id": Colour,
}


def resolve_product_attributes(db, actor, resource, ids):
    models = {
        "categories": Category,
        "brands": Brand,
        "units": Unit,
        "sizes": Size,
        "colours": Colour,
    }

    model = models.get(resource)

    if model is None or not 1 <= len(ids) <= 100:
        raise HTTPException(422, "Invalid catalogue lookup")

    if actor.is_platform_admin:
        raise HTTPException(403, "Permission denied")

    rows = (
        db.query(model.id, model.name, model.status)
        .filter(
            model.business_id == actor.business_id,
            model.id.in_(ids),
        )
        .all()
    )

    return [
        {"id": row.id, "name": row.name, "status": row.status}
        for row in rows
    ]


def validate_product_attributes(db, business_id, values):
    for field, model in PRODUCT_ATTRIBUTES.items():
        attribute_id = values.get(field)

        if attribute_id is None:
            continue

        row = (
            db.query(model)
            .filter(
                model.id == attribute_id,
                model.business_id == business_id,
                model.status == "active",
            )
            .with_for_update(read=True)
            .first()
        )

        if row is None:
            label = field.removesuffix("_id").capitalize()
            raise HTTPException(
                404, f"{label} not found or inactive"
            )


def is_barcode_conflict(error):
    original = error.orig

    return (
        getattr(original, "sqlstate", None) == "23505"
        and getattr(
            getattr(original, "diag", None),
            "constraint_name", None,
        ) == "uq_products_business_active_barcode"
    )


def create_product_in_transaction(db, product, current_user):
    """Create and flush only; the caller owns the transaction."""
    business_id = current_user.business_id
    validate_product_attributes(
        db, business_id, product.model_dump()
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
                    brand_id=product.brand_id,
                    unit_id=product.unit_id,
                    size_id=product.size_id,
                    colour_id=product.colour_id,
                    description=product.description,
                    model_number=product.model_number,
                    manufacturer_reference=product.manufacturer_reference,
                    wholesale_price=product.wholesale_price,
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

    return new_product


def create_product(product, current_user, idempotency_key=None):
    if product.opening_stock is not None:
        from app.services.inventory_service import post_opening
        return post_opening(product.opening_stock, current_user, idempotency_key, product=product)
    db = tenant_session(current_user)

    try:
        authorize_product_mutation(db, current_user, "products.create")

        new_product = create_product_in_transaction(db, product, current_user)

        # INSERT RETURNING already hydrated generated fields during flush.
        # Detach before commit so serialization cannot open a second transaction.
        db.expunge(new_product)
        db.commit()

        return new_product

    except IntegrityError as error:
        db.rollback()
        if is_barcode_conflict(error):
            raise HTTPException(
                status_code=409,
                detail="Barcode already exists on an active product"
            ) from None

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
            .with_for_update()
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        updates = product_update.model_dump(exclude_unset=True)

        changed_attributes = {
            field: updates[field]
            for field in PRODUCT_ATTRIBUTES
            if field in updates
            and updates[field] != getattr(product, field)
        }

        validate_product_attributes(
            db, business_id, changed_attributes
        )

        for field, value in updates.items():
            setattr(product, field, value)

        db.flush()
        db.refresh(product)
        db.expunge(product)
        db.commit()

        return product

    except IntegrityError as error:
        db.rollback()
        if is_barcode_conflict(error):
            raise HTTPException(
                status_code=409,
                detail="Barcode already exists on an active product"
            ) from None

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

        db.flush()
        db.refresh(product)
        db.expunge(product)
        db.commit()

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
        authorize_product_mutation(
            db, current_user, {"products.update", "suppliers.read"}
        )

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
            .with_for_update()
            .first()
        )

        if not supplier:
            raise HTTPException(
                status_code=404,
                detail="Supplier not found"
            )

        if supplier.status != "active":
            raise HTTPException(
                status_code=409,
                detail="Inactive supplier cannot be assigned"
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


def get_suppliers_for_product_in_transaction(db, product_id, current_user):
    business_id = current_user.business_id
    from app.services.supplier_service import serialize_supplier_list_item

    authorize_product_read(db, current_user, "suppliers.read")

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

    suppliers = (
        db.query(Supplier)
        .join(
            ProductSupplier,
            ProductSupplier.supplier_id == Supplier.id
        )
        .filter(
            ProductSupplier.product_id == product_id,
            ProductSupplier.business_id == business_id,
            Supplier.business_id == business_id
        )
        .order_by(Supplier.name, Supplier.id)
        .all()
    )

    return [
        serialize_supplier_list_item(row)
        for row in suppliers
    ]



def get_suppliers_for_product(product_id, current_user):
    db = tenant_session(current_user)

    try:
        return get_suppliers_for_product_in_transaction(
            db, product_id, current_user
        )
    finally:
        db.close()
