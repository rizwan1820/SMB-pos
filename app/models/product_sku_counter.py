from sqlalchemy import BigInteger, CheckConstraint, Column, ForeignKey, Uuid

from app.database.base import Base


class ProductSkuCounter(Base):
    __tablename__ = "product_sku_counters"

    business_id = Column(
        Uuid,
        ForeignKey("businesses.id"),
        primary_key=True,
    )
    last_value = Column(BigInteger, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "last_value > 0",
            name="ck_product_sku_counter_positive",
        ),
    )
