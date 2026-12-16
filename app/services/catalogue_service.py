from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.database.tenant_context import tenant_session
from app.models.catalogue import Brand, Unit, Size, Colour
from app.services.pagination import paginate_query
from app.services.product_service import authorize_product_mutation


MODELS = {
    "brands": Brand,
    "units": Unit,
    "sizes": Size,
    "colours": Colour,
}


def catalogue_model(resource):
    model = MODELS.get(resource)

    if model is None:
        raise HTTPException(404, "Catalogue resource not found")

    return model


def serialize_attribute(row):
    return {
        "id": row.id,
        "name": row.name,
        "status": row.status,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


def list_attributes(
    db, actor, resource, *,
    search="", status=None,
    limit=25, offset=0,
    sort_by="name", sort_order="asc",
    include_total=True,
):
    model = catalogue_model(resource)

    query = db.query(model).filter(
        model.business_id == actor.business_id
    )

    if search:
        query = query.filter(
            model.name.ilike(f"%{search}%")
        )

    if status:
        query = query.filter(model.status == status)

    columns = {
        "name": model.name,
        "status": model.status,
    }

    if sort_by not in columns or sort_order not in ("asc", "desc"):
        raise ValueError("Invalid catalogue sorting")

    column = columns[sort_by]

    ordering = (
        column.desc()
        if sort_order == "desc"
        else column.asc()
    )

    query = query.order_by(ordering, model.id)

    return paginate_query(
        query,
        limit=limit,
        offset=offset,
        include_total=include_total,
    )


def raise_integrity_error(error, resource):
    original = error.orig

    constraint = getattr(
        getattr(original, "diag", None),
        "constraint_name",
        None,
    )

    if (
        getattr(original, "sqlstate", None) == "23505"
        and constraint == f"uq_{resource}_business_name"
    ):
        raise HTTPException(
            409, "Name already exists in this business"
        ) from None

    raise HTTPException(
        400, "Invalid catalogue data"
    ) from None


def create_attribute(resource, payload, actor):
    model = catalogue_model(resource)
    db = tenant_session(actor)

    try:
        authorize_product_mutation(
            db, actor, "products.create"
        )

        row = model(
            business_id=actor.business_id,
            name=payload.name,
            status="active",
        )

        db.add(row)
        db.flush()

        result = serialize_attribute(row)

        db.commit()
        return result

    except IntegrityError as error:
        db.rollback()
        raise_integrity_error(error, resource)

    finally:
        db.close()


def mutate_attribute(
    resource, attribute_id, actor,
    *, payload=None, archive=False,
):
    model = catalogue_model(resource)
    db = tenant_session(actor)

    try:
        authorize_product_mutation(
            db, actor, "products.update"
        )

        row = (
            db.query(model)
            .filter(
                model.id == attribute_id,
                model.business_id == actor.business_id,
            )
            .with_for_update()
            .first()
        )

        if row is None:
            raise HTTPException(
                404, "Catalogue attribute not found"
            )

        if archive:
            row.status = "archived"
        else:
            if row.status == "archived":
                raise HTTPException(
                    409, "Archived attribute cannot be edited"
                )

            row.name = payload.name

        db.flush()

        result = serialize_attribute(row)

        db.commit()
        return result

    except IntegrityError as error:
        db.rollback()
        raise_integrity_error(error, resource)

    finally:
        db.close()
