from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.auth.admin_policy import audit_admin
from app.database.tenant_context import tenant_session
from app.models.supplier_category import SupplierCategory
from app.schemas.supplier import SupplierCategoryResponse
from app.services.pagination import paginate_query, map_page
from app.services.product_service import authorize_product_mutation, authorize_product_read
from app.services.master_data_request_service import (
    request_fingerprint,
    reserve_request,
    complete_request,
)


MANAGE_PERMISSION = "suppliers.category.manage"
CREATE_OPERATION = "supplier_category_create"


def serialize_category(row):
    return SupplierCategoryResponse.model_validate(row).model_dump()


def list_categories(
    db, actor, search="", status=None,
    limit=25, offset=0, include_total=True,
    sort_by="name", sort_order="asc",
):
    authorize_product_read(
        db, actor, "suppliers.read"
    )

    if status not in (None, "active", "archived"):
        raise HTTPException(422, "Invalid category status")

    search = (search or "").strip()

    if len(search) > 100:
        raise HTTPException(422, "Search exceeds maximum length")

    query = db.query(SupplierCategory).filter(
        SupplierCategory.business_id == actor.business_id
    )

    if search:
        query = query.filter(
            SupplierCategory.name.icontains(
                search, autoescape=True
            )
        )

    if status is not None:
        query = query.filter(
            SupplierCategory.status == status
        )

    columns = {
        "name": SupplierCategory.name,
        "status": SupplierCategory.status,
        "created_at": SupplierCategory.created_at,
        "updated_at": SupplierCategory.updated_at,
    }

    if sort_by not in columns or sort_order not in ("asc", "desc"):
        raise HTTPException(422, "Invalid category sorting")

    column = columns[sort_by]
    ordering = column.desc() if sort_order == "desc" else column.asc()

    query = query.order_by(ordering, SupplierCategory.id)

    page = paginate_query(
        query,
        limit=limit,
        offset=offset,
        include_total=include_total,
    )

    return map_page(page, serialize_category)


def get_category_profile(db, actor, category_id):
    authorize_product_read(
        db, actor, "suppliers.read"
    )

    row = (
        db.query(SupplierCategory)
        .filter(
            SupplierCategory.id == category_id,
            SupplierCategory.business_id == actor.business_id,
        )
        .first()
    )

    if row is None:
        raise HTTPException(
            404, "Supplier category not found"
        )

    return serialize_category(row)


def raise_category_integrity_error(error):
    original = error.orig

    constraint = getattr(
        getattr(original, "diag", None),
        "constraint_name",
        None,
    )

    duplicate = (
        getattr(original, "sqlstate", None) == "23505"
        and constraint == "uq_supplier_categories_business_name"
    )

    sqlite_duplicate = (
        getattr(original, "sqlite_errorname", None)
        == "SQLITE_CONSTRAINT_UNIQUE"
        and "uq_supplier_categories_business_name_sqlite"
        in str(original)
    )

    if duplicate or sqlite_duplicate:
        raise HTTPException(
            409, "Supplier category name already exists"
        ) from None

    raise HTTPException(
        400, "Invalid supplier category data"
    ) from None


def create_category_in_transaction(
    db, payload, actor, idempotency_key,
):
    if not isinstance(idempotency_key, UUID):
        raise HTTPException(
            422, "A UUID Idempotency-Key is required"
        )

    authorize_product_mutation(
        db, actor, MANAGE_PERMISSION
    )

    existing = reserve_request(
        db,
        actor,
        CREATE_OPERATION,
        idempotency_key,
        request_fingerprint(payload),
    )

    if existing is not None:
        return SupplierCategoryResponse.model_validate(
            existing
        )

    row = SupplierCategory(
        business_id=actor.business_id,
        name=payload.name,
        status="active",
        version=1,
    )

    db.add(row)
    db.flush()

    audit_admin(
        db, actor, "supplier_category.created", row.id,
        {
            "status": row.status,
            "version": row.version,
        },
    )

    response = SupplierCategoryResponse.model_validate(row)

    complete_request(
        db,
        actor,
        CREATE_OPERATION,
        idempotency_key,
        response.model_dump(mode="json"),
    )

    return response


def create_category(payload, actor, idempotency_key):
    db = tenant_session(actor)

    try:
        result = create_category_in_transaction(
            db, payload, actor, idempotency_key
        )

        db.commit()
        return result

    except IntegrityError as error:
        db.rollback()
        raise_category_integrity_error(error)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def find_category(db, actor, category_id):
    row = (
        db.query(SupplierCategory)
        .filter(
            SupplierCategory.id == category_id,
            SupplierCategory.business_id == actor.business_id,
        )
        .with_for_update()
        .first()
    )

    if row is None:
        raise HTTPException(
            404, "Supplier category not found"
        )

    return row


def validate_version(row, version):
    if row.version != version:
        raise HTTPException(
            409,
            "Supplier category has changed. Reload before retrying.",
        )


def increment_version(row):
    if row.version >= 2147483647:
        raise HTTPException(
            409, "Supplier category version limit reached"
        )

    row.version += 1


def mutate_category_in_transaction(
    db, category_id, payload, actor, *, archive=False,
):
    authorize_product_mutation(
        db, actor, MANAGE_PERMISSION
    )

    row = find_category(db, actor, category_id)

    validate_version(row, payload.version)

    if archive:
        if row.status != "archived":
            previous_status = row.status
            previous_version = row.version
            increment_version(row)
            row.status = "archived"
            db.flush()

            audit_admin(
                db, actor, "supplier_category.archived", row.id,
                {
                    "previous_status": previous_status,
                    "status": row.status,
                    "previous_version": previous_version,
                    "version": row.version,
                },
            )

        return serialize_category(row)

    updates = payload.model_dump(exclude_unset=True)
    updates.pop("version")

    if "status" in updates:
        raise HTTPException(
            422, "Use the dedicated category status operation"
        )

    if row.status != "active":
        raise HTTPException(
            409, "Archived supplier category cannot be edited"
        )

    if "name" in updates and row.name != updates["name"]:
        previous_version = row.version
        increment_version(row)
        row.name = updates["name"]
        db.flush()

        audit_admin(
            db, actor, "supplier_category.updated", row.id,
            {
                "changed_fields": ["name"],
                "previous_version": previous_version,
                "version": row.version,
            },
        )

    return serialize_category(row)


def mutate_category(
    category_id, payload, actor, *, archive=False,
):
    db = tenant_session(actor)

    try:
        result = mutate_category_in_transaction(
            db, category_id, payload, actor,
            archive=archive,
        )

        db.commit()
        return result

    except IntegrityError as error:
        db.rollback()
        raise_category_integrity_error(error)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
