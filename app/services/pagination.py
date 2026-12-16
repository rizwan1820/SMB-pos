def paginate_query(query, *, limit, offset, include_total=False):
    """Paginate an already authorized and filtered collection query."""
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")

    if offset < 0:
        raise ValueError("offset must be non-negative")

    total = None

    if include_total:
        total = query.order_by(None).count()

    items = query.limit(limit).offset(offset).all()

    if not include_total:
        return items

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


def collection_query(query, *, columns, sort_by, sort_order, searches=(), search=None):
    """Apply only caller-allowlisted columns to a tenant-scoped query."""
    from fastapi import HTTPException
    from sqlalchemy import or_, cast, String
    if sort_by not in columns or sort_order not in {"asc", "desc"}:
        raise HTTPException(status_code=422, detail="Invalid collection sort")
    if search and search.strip():
        query = query.filter(or_(*(cast(column, String).ilike(f"%{search.strip()}%") for column in searches)))
    column = columns[sort_by]
    return query.order_by(None).order_by(column.desc() if sort_order == "desc" else column.asc())


def map_page(page, transform):
    if isinstance(page, dict):
        return dict(page, items=[transform(row) for row in page["items"]])
    return [transform(row) for row in page]
