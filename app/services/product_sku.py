from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert

from app.models.product_sku_counter import ProductSkuCounter


MAX_SKU_ATTEMPTS = 100
MAX_COUNTER_VALUE = 9223372036854775807


def next_product_sku(db, business_id) -> str:
    statement = insert(ProductSkuCounter).values(
        business_id=business_id,
        last_value=1,
    )

    statement = statement.on_conflict_do_update(
        index_elements=[ProductSkuCounter.business_id],
        set_={
            "last_value": ProductSkuCounter.last_value + 1,
        },
        where=ProductSkuCounter.last_value < MAX_COUNTER_VALUE,
    ).returning(ProductSkuCounter.last_value)

    number = db.execute(statement).scalar_one_or_none()

    if number is None:
        raise HTTPException(
            status_code=409,
            detail="Automatic SKU sequence exhausted",
        )

    return f"SKU-{number:06d}"


def recover_product_sku(db, business_id) -> str:
    """Recover after a collision while holding the counter row lock.

    The caller must already have allocated a number in this
    transaction. Counter advancement and product creation remain
    atomic.
    """
    # Each recursive step probes the normalized unique index. Stop at the
    # first gap; never inspect distant numeric SKUs or cast their suffixes.
    statement = text("""
        WITH RECURSIVE candidates(number) AS (
            SELECT last_value + 1
            FROM public.product_sku_counters
            WHERE business_id = :business_id
              AND last_value < 9223372036854775807
            UNION ALL
            SELECT c.number + 1 FROM candidates c
            WHERE c.number < 9223372036854775807
              AND EXISTS (
                SELECT 1 FROM public.products p
                WHERE p.business_id = :business_id
                  AND lower(btrim(p.sku)) = 'sku-' ||
                    lpad(c.number::text, greatest(6, length(c.number::text)), '0')
              )
        ), target AS (
            SELECT number FROM candidates c
            WHERE NOT EXISTS (
                SELECT 1 FROM public.products p
                WHERE p.business_id = :business_id
                  AND lower(btrim(p.sku)) = 'sku-' ||
                    lpad(c.number::text, greatest(6, length(c.number::text)), '0')
            )
        )
        UPDATE public.product_sku_counters c
        SET last_value = t.number
        FROM target t
        WHERE c.business_id = :business_id
        RETURNING c.last_value
    """)

    number = db.execute(
        statement, {"business_id": business_id}
    ).scalar_one_or_none()

    if number is None:
        raise HTTPException(
            status_code=409,
            detail="Automatic SKU sequence exhausted",
        )

    return f"SKU-{number:06d}"
