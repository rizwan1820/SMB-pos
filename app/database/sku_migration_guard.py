"""Read-only seed inspection; never rewinds a counter or changes product SKUs."""
from sqlalchemy import text


CANONICAL_SKUS = """
    SELECT DISTINCT business_id, number
    FROM (
        SELECT business_id,
               substring(btrim(sku) from '[0-9]+$')::numeric AS number,
               substring(btrim(sku) from '[0-9]+$') AS suffix
        FROM public.products WHERE lower(btrim(sku)) ~ '^sku-[0-9]+$'
    ) parsed
    WHERE number BETWEEN 1 AND 9223372036854775807
      AND suffix = lpad(number::text, greatest(6, length(number::text)), '0')
"""


def prevent_unsafe_initial_sku_seed(connection):
    """Run inside Alembic's migration transaction before immutable b5 can seed.

    Empty installations pass. Already provisioned counters are never changed.
    Sparse canonical histories fail before any migration is executed.
    """
    products, counters = connection.execute(text(
        "SELECT to_regclass('public.products'), to_regclass('public.product_sku_counters')"
    )).one()
    if counters is not None or products is None:
        return
    # Fail closed if this migration role cannot inspect the complete catalog.
    connection.execute(text("SET LOCAL row_security = off"))
    connection.execute(text("LOCK TABLE public.products IN SHARE ROW EXCLUSIVE MODE"))
    unsafe = connection.execute(text(f"""
        WITH canonical AS ({CANONICAL_SKUS})
        SELECT EXISTS (
            SELECT business_id FROM canonical GROUP BY business_id
            HAVING max(number) <> count(*) OR max(number) = 9223372036854775807
        )
    """)).scalar_one()
    if unsafe:
        raise RuntimeError(
            "Unsafe historical SKU high-watermark seed: sparse or exhausted canonical range. "
            "Migration stopped without resetting counters or rewriting SKUs; reviewed reconciliation required."
        )


def audit_sku_counters(connection):
    """Candidate affected businesses, not proof of historical seed provenance."""
    connection.execute(text("SET LOCAL row_security = off"))
    return connection.execute(text(f"""
        WITH canonical AS ({CANONICAL_SKUS}), numbered AS (
            SELECT business_id, number,
                   row_number() OVER (PARTITION BY business_id ORDER BY number) AS position
            FROM canonical
        ), gaps AS (
            SELECT business_id, max(number) AS highest,
                   coalesce(min(position) FILTER (WHERE number > position), max(number) + 1) AS first_gap
            FROM numbered GROUP BY business_id
        )
        SELECT c.business_id, c.last_value,
               coalesce(g.first_gap, 1) AS first_gap,
               c.last_value = 9223372036854775807 AS exhausted,
               coalesce(g.first_gap, 1) <= c.last_value AS possible_high_watermark_seed
        FROM public.product_sku_counters c LEFT JOIN gaps g USING (business_id)
        WHERE coalesce(g.first_gap, 1) <= c.last_value
           OR c.last_value = 9223372036854775807
        ORDER BY c.business_id
    """)).mappings().all()
