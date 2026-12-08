from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.database.tenant_context import tenant_session
from app.models.supplier import Supplier


def get_suppliers_for_business(current_user, search="", active_only=False, limit=25, offset=0):
    business_id = current_user.business_id
    db = tenant_session(current_user)

    try:
        query = db.query(Supplier).filter(Supplier.business_id == business_id)
        if search:
            query = query.filter(Supplier.name.ilike(f"%{search}%"))
        if active_only:
            query = query.filter(Supplier.status == "active")
        return query.order_by(Supplier.name, Supplier.id).limit(limit).offset(offset).all()

    finally:
        db.close()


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
