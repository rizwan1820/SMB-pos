"""Opt-in supplier codes for SQLite ORM fixtures, never production allocation.

This supplies fixture values only; PostgreSQL tests own allocation, rollback,
concurrency and trigger enforcement evidence. No SQL or checkouts are added.
"""
from itertools import count

from sqlalchemy import event

from app.models.supplier import Supplier


def install_supplier_codes(engine):
    """Install for one SQLite engine; return cleanup for TestCase.addCleanup."""
    if engine.dialect.name != "sqlite":
        raise ValueError("Supplier fixture codes require SQLite")
    sequence = count(1)

    def supply_code(mapper, connection, supplier):
        if connection.engine is engine and supplier.supplier_code is None:
            supplier.supplier_code = f"SUP-{next(sequence):06d}"

    event.listen(Supplier, "before_insert", supply_code)

    def cleanup():
        event.remove(Supplier, "before_insert", supply_code)

    return cleanup
