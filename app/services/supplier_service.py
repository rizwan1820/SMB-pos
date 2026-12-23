from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.auth.admin_policy import audit_admin
from app.database.tenant_context import tenant_session
from app.models.supplier import Supplier
from app.models.supplier_category import SupplierCategory
from app.services.pagination import paginate_query, map_page
from app.schemas.supplier import SupplierListItem, mask_supplier_identifier
from app.services.product_service import authorize_product_mutation, authorize_product_read


def serialize_supplier_list_item(row):
    item = SupplierListItem.model_validate(row)
    return item.model_copy(update={
        "cnic_masked": mask_supplier_identifier(row.cnic),
        "ntn_masked": mask_supplier_identifier(row.ntn),
        "strn_masked": mask_supplier_identifier(row.strn),
    }).model_dump()


def get_suppliers_for_business(
    current_user, search="", active_only=False,
    limit=25, offset=0, include_total=False,
    sort_by="name", sort_order="asc",
    category_id=None, status=None,
):
    db = tenant_session(current_user)
    try:
        return get_suppliers_in_transaction(
            db, current_user,
            search=search, active_only=active_only,
            limit=limit, offset=offset,
            include_total=include_total,
            sort_by=sort_by, sort_order=sort_order,
            category_id=category_id, status=status,
        )
    finally:
        db.close()


def get_suppliers_in_transaction(
    db, current_user, search="", active_only=False,
    limit=25, offset=0, include_total=False,
    sort_by="name", sort_order="asc",
    category_id=None, status=None,
):
    business_id = current_user.business_id

    authorize_product_read(
        db, current_user, "suppliers.read"
    )

    if status not in (None, "active", "inactive", "archived"):
        raise HTTPException(422, "Invalid supplier status")

    if active_only and status not in (None, "active"):
        raise HTTPException(422, "Conflicting supplier status filters")

    search = (search or "").strip()

    if len(search) > 255:
        raise HTTPException(422, "Search exceeds maximum length")

    query = db.query(Supplier).filter(
        Supplier.business_id == business_id
    )

    if search:
        query = query.filter(or_(*(
            column.icontains(search, autoescape=True)
            for column in (
                Supplier.supplier_code,
                Supplier.name,
                Supplier.contact_person,
                Supplier.phone,
                Supplier.alternative_phone,
                Supplier.email,
                Supplier.city,
            )
        )))

    if active_only:
        query = query.filter(Supplier.status == "active")
    elif status is not None:
        query = query.filter(Supplier.status == status)

    if category_id is not None:
        query = query.filter(Supplier.category_id == category_id)

    columns = {
        "name": Supplier.name,
        "contact_person": Supplier.contact_person,
        "phone": Supplier.phone,
        "email": Supplier.email,
        "status": Supplier.status,
        "city": Supplier.city,
        "created_at": Supplier.created_at,
        "updated_at": Supplier.updated_at,
    }

    if sort_by not in columns or sort_order not in ("asc", "desc"):
        raise HTTPException(422, "Invalid supplier sorting")

    column = columns[sort_by]
    ordering = column.desc() if sort_order == "desc" else column.asc()

    query = query.order_by(ordering.nullslast(), Supplier.id)

    page = paginate_query(
        query, limit=limit, offset=offset,
        include_total=include_total,
    )

    return map_page(page, serialize_supplier_list_item)


def validate_supplier_category(db, business_id, category_id):
    if category_id is None:
        return

    from app.models.supplier_category import SupplierCategory

    category = (
        db.query(SupplierCategory)
        .filter(
            SupplierCategory.id == category_id,
            SupplierCategory.business_id == business_id,
            SupplierCategory.status == "active",
        )
        .with_for_update(read=True)
        .first()
    )

    if category is None:
        raise HTTPException(422, "Supplier category unavailable")


def create_supplier_in_transaction(db, supplier, current_user):
    from sqlalchemy import func

    business_id = current_user.business_id

    validate_supplier_category(
        db, business_id, supplier.category_id
    )

    duplicate = (
        db.query(Supplier.id)
        .filter(
            Supplier.business_id == business_id,
            func.lower(func.trim(Supplier.name))
            == func.lower(supplier.name),
        )
        .first()
    )

    new_supplier = Supplier(
        business_id=business_id,
        status="active",
        version=1,
        **supplier.model_dump()
    )

    db.add(new_supplier)
    db.flush()

    audit_admin(
        db, current_user, "supplier.created", new_supplier.id,
        {
            "supplier_code": new_supplier.supplier_code,
            "version": new_supplier.version,
            "status": new_supplier.status,
            "category_id": (
                str(new_supplier.category_id)
                if new_supplier.category_id is not None else None
            ),
        },
    )

    warnings = []

    if duplicate is not None:
        warnings.append({
            "code": "duplicate_name",
            "message": "A supplier with this name already exists."
        })

    return new_supplier, warnings


def create_supplier(supplier, current_user, idempotency_key=None):
    from uuid import UUID

    from app.schemas.supplier import SupplierRegistrationResponse
    from app.services.master_data_request_service import (
        request_fingerprint,
        reserve_request,
        complete_request,
    )

    if not isinstance(idempotency_key, UUID):
        raise HTTPException(
            422, "A UUID Idempotency-Key is required"
        )

    operation = "supplier_create"
    db = tenant_session(current_user)

    try:
        authorize_product_mutation(
            db, current_user, "suppliers.create"
        )

        fingerprint = request_fingerprint(supplier)

        existing = reserve_request(
            db,
            current_user,
            operation,
            idempotency_key,
            fingerprint,
        )

        if existing is not None:
            # Legacy registration results predate supplier codes.
            # Enrich the response without modifying stored history.
            if "supplier_code" not in existing:
                row = find_supplier(
                    db, current_user, UUID(str(existing["id"]))
                )
                existing = {
                    **existing,
                    "supplier_code": row.supplier_code,
                }

            return SupplierRegistrationResponse.model_validate(
                existing
            )

        row, warnings = create_supplier_in_transaction(
            db, supplier, current_user
        )

        response = SupplierRegistrationResponse(
            id=row.id,
            supplier_code=row.supplier_code,
            status=row.status,
            version=row.version,
            warnings=warnings,
        )

        result = response.model_dump(mode="json")

        complete_request(
            db,
            current_user,
            operation,
            idempotency_key,
            result,
        )

        db.commit()

        return response

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            400, "Invalid supplier data"
        ) from None

    except DBAPIError as error:
        db.rollback()
        original = error.orig
        diagnostic = getattr(original, "diag", None)

        if (
            getattr(original, "sqlstate", None) == "22003"
            and getattr(diagnostic, "message_primary", None)
            == "Supplier code sequence exhausted"
        ):
            raise HTTPException(
                409, "Supplier code sequence exhausted"
            ) from None

        raise

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def find_supplier(db, actor, supplier_id, lock=False):
    query = db.query(Supplier).filter(
        Supplier.id == supplier_id,
        Supplier.business_id == actor.business_id,
    )

    if lock:
        query = query.with_for_update()

    row = query.first()

    if row is None:
        raise HTTPException(404, "Supplier not found")

    return row


def get_supplier_profile(db, actor, supplier_id):
    authorize_product_read(
        db, actor, "suppliers.read"
    )

    result = (
        db.query(Supplier, SupplierCategory.name, SupplierCategory.status)
        .outerjoin(
            SupplierCategory,
            (SupplierCategory.id == Supplier.category_id)
            & (SupplierCategory.business_id == Supplier.business_id),
        )
        .filter(Supplier.id == supplier_id, Supplier.business_id == actor.business_id)
        .first()
    )
    if result is None:
        raise HTTPException(404, "Supplier not found")
    row, category_name, category_status = result
    return {
        **serialize_supplier_list_item(row),
        "category_name": category_name,
        "category_status": category_status,
    }


def validate_supplier_version(row, expected_version):
    if row.version != expected_version:
        raise HTTPException(
            409,
            "Supplier has changed. Reload before retrying.",
        )


def increment_supplier_version(row):
    if row.version >= 2147483647:
        raise HTTPException(409, "Supplier version limit reached")

    row.version += 1


def update_supplier_in_transaction(
    db, supplier_id, payload, actor,
):
    authorize_product_mutation(
        db, actor, "suppliers.update"
    )

    updates = payload.model_dump(exclude_unset=True)
    expected_version = updates.pop("version")

    if "status" in updates:
        raise HTTPException(
            422, "Use the dedicated supplier status operation"
        )

    row = find_supplier(db, actor, supplier_id, lock=True)

    validate_supplier_version(row, expected_version)

    if row.status != "active":
        raise HTTPException(409, "Inactive supplier cannot be edited")

    if (
        "category_id" in updates
        and updates["category_id"] != row.category_id
    ):
        validate_supplier_category(
            db, actor.business_id, updates["category_id"]
        )

    changed = {
        field: value
        for field, value in updates.items()
        if getattr(row, field) != value
    }

    if changed:
        previous_version = row.version
        previous_category_id = row.category_id
        increment_supplier_version(row)

        for field, value in changed.items():
            setattr(row, field, value)

        db.flush()

        details = {
            "changed_fields": sorted(changed),
            "previous_version": previous_version,
            "version": row.version,
        }

        if "category_id" in changed:
            details["previous_category_id"] = (
                str(previous_category_id)
                if previous_category_id is not None else None
            )
            details["category_id"] = (
                str(row.category_id)
                if row.category_id is not None else None
            )

        audit_admin(
            db, actor, "supplier.updated", row.id, details
        )

    return serialize_supplier_list_item(row)


def update_supplier(supplier_id, supplier_update, current_user):
    db = tenant_session(current_user)

    try:
        result = update_supplier_in_transaction(
            db, supplier_id, supplier_update, current_user
        )

        db.commit()
        return result

    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "Invalid supplier data") from None

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def archive_supplier_in_transaction(
    db, supplier_id, payload, actor,
):
    authorize_product_mutation(
        db, actor, "suppliers.archive"
    )

    row = find_supplier(db, actor, supplier_id, lock=True)

    validate_supplier_version(row, payload.version)

    if row.status != "archived":
        previous_status = row.status
        previous_version = row.version
        increment_supplier_version(row)
        row.status = "archived"
        db.flush()

        audit_admin(
            db, actor, "supplier.archived", row.id,
            {
                "previous_status": previous_status,
                "status": row.status,
                "previous_version": previous_version,
                "version": row.version,
            },
        )

    return serialize_supplier_list_item(row)


def archive_supplier(supplier_id, payload, current_user):
    db = tenant_session(current_user)

    try:
        result = archive_supplier_in_transaction(
            db, supplier_id, payload, current_user
        )

        db.commit()
        return result

    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "Invalid supplier data") from None

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def reactivate_supplier_in_transaction(
    db, supplier_id, payload, actor,
):
    authorize_product_mutation(
        db, actor, "suppliers.reactivate"
    )

    row = find_supplier(db, actor, supplier_id, lock=True)

    validate_supplier_version(row, payload.version)

    if row.status in ("inactive", "archived"):
        previous_status = row.status
        previous_version = row.version
        increment_supplier_version(row)
        row.status = "active"
        db.flush()

        audit_admin(
            db, actor, "supplier.reactivated", row.id,
            {
                "previous_status": previous_status,
                "status": row.status,
                "previous_version": previous_version,
                "version": row.version,
            },
        )

    elif row.status != "active":
        raise HTTPException(409, "Invalid supplier status")

    return serialize_supplier_list_item(row)


def reactivate_supplier(supplier_id, payload, current_user):
    db = tenant_session(current_user)

    try:
        result = reactivate_supplier_in_transaction(
            db, supplier_id, payload, current_user
        )

        db.commit()
        return result

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            400, "Invalid supplier data"
        ) from None

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
