from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.database.tenant_context import tenant_session
from app.models.supplier import Supplier
from app.services.pagination import paginate_query


def get_suppliers_for_business(
    current_user, search="", active_only=False,
    limit=25, offset=0, include_total=False,
    sort_by="name", sort_order="asc",
):
    db = tenant_session(current_user)
    try:
        return get_suppliers_in_transaction(
            db, current_user,
            search=search, active_only=active_only,
            limit=limit, offset=offset,
            include_total=include_total,
            sort_by=sort_by, sort_order=sort_order,
        )
    finally:
        db.close()


def get_suppliers_in_transaction(
    db, current_user, search="", active_only=False,
    limit=25, offset=0, include_total=False,
    sort_by="name", sort_order="asc",
):
    business_id = current_user.business_id
    query = db.query(Supplier).filter(Supplier.business_id == business_id)
    if search:
        query = query.filter(Supplier.name.ilike(f"%{search}%"))
    if active_only:
        query = query.filter(Supplier.status == "active")
    columns = {
        "name": Supplier.name,
        "contact_person": Supplier.contact_person,
        "phone": Supplier.phone,
        "email": Supplier.email,
        "status": Supplier.status,
    }
    if sort_by not in columns or sort_order not in ("asc", "desc"):
        raise ValueError("Invalid supplier sorting")

    column = columns[sort_by]
    ordering = column.desc() if sort_order == "desc" else column.asc()
    query = query.order_by(ordering.nullslast(), Supplier.id)

    return paginate_query(
        query, limit=limit, offset=offset,
        include_total=include_total,
    )


def create_supplier(supplier, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        new_supplier = Supplier(
            business_id=business_id,
            name=supplier.name,
            contact_person=supplier.contact_person,
            phone=supplier.phone,
            email=supplier.email,
            address=supplier.address,
            notes=supplier.notes
        )

        db.add(new_supplier)
        db.commit()
        db.refresh(new_supplier)

        return new_supplier

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid supplier data"
        )

    finally:
        db.close()


def update_supplier(supplier_id, supplier_update, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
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

        updates = supplier_update.model_dump(exclude_unset=True)

        for field, value in updates.items():
            setattr(supplier, field, value)

        db.commit()
        db.refresh(supplier)

        return supplier

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid supplier data"
        )

    finally:
        db.close()


def archive_supplier(supplier_id, current_user):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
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

        supplier.status = "archived"

        db.commit()
        db.refresh(supplier)

        return supplier

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Invalid supplier data"
        )

    finally:
        db.close()
