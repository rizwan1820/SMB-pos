from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.database.tenant_context import tenant_session
from app.models.category import Category
from app.services.pagination import paginate_query
from app.services.product_service import authorize_product_mutation


def create_category(category, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        authorize_product_mutation(
            db, current_user, "products.create"
        )
        new_category = Category(
            name=category.name,
            business_id=business_id
        )

        db.add(new_category)
        db.commit()
        db.refresh(new_category)

        return new_category

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid business or category data"
        )

    finally:
        db.close()

def get_categories_for_business(
    current_user, *, include_total=False,
    limit=25, offset=0, search="",
    sort_by="name", sort_order="asc",
):
    db = tenant_session(current_user)
    try:
        return get_categories_in_transaction(
            db, current_user,
            include_total=include_total,
            limit=limit, offset=offset, search=search,
            sort_by=sort_by, sort_order=sort_order,
        )
    finally:
        db.close()


def get_categories_in_transaction(
    db, current_user, *, include_total=False,
    limit=25, offset=0, search="",
    sort_by="name", sort_order="asc",
):
    business_id = current_user.business_id
    query = db.query(Category).filter(
        Category.business_id == business_id
    )

    # Preserve the complete legacy category collection.
    if not include_total:
        return query.all()

    if search:
        query = query.filter(
            Category.name.ilike(f"%{search}%")
        )

    columns = {
        "name": Category.name,
        "status": Category.status,
    }

    if sort_by not in columns or sort_order not in ("asc", "desc"):
        raise ValueError("Invalid category sorting")

    column = columns[sort_by]
    ordering = column.desc() if sort_order == "desc" else column.asc()
    query = query.order_by(ordering.nullslast(), Category.id)

    return paginate_query(
        query, limit=limit, offset=offset,
        include_total=True,
    )


def update_category(category_id, category_update, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        authorize_product_mutation(
            db, current_user, "products.update"
        )
        category = (
            db.query(Category)
            .filter(
                Category.id == category_id,
                Category.business_id == business_id
            )
            .first()
        )

        if not category:
            raise HTTPException(
                status_code=404,
                detail="Category not found"
            )

        category.name = category_update.name

        db.commit()
        db.refresh(category)

        return category

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid category data"
        )

    finally:
        db.close()


def archive_category(category_id, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        authorize_product_mutation(
            db, current_user, "products.update"
        )
        category = (
            db.query(Category)
            .filter(
                Category.id == category_id,
                Category.business_id == business_id
            )
            .first()
        )

        if not category:
            raise HTTPException(
                status_code=404,
                detail="Category not found"
            )

        category.status = "archived"

        db.commit()
        db.refresh(category)

        return category

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid category data"
        )

    finally:
        db.close()
