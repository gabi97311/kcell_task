from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.base import Base, TimestampMixin
from src.products.model import Product
from src.tariffs.model import Tariff


class ProductTariff(TimestampMixin, Base):
    __tablename__ = "product_tariffs"
    __table_args__ = (
        UniqueConstraint(
            "product_id",
            "tariff_id",
            name="uq_product_tariffs_product_tariff",
        ),
        CheckConstraint(
            "price_with_tariff IS NULL OR price_with_tariff > 0",
            name="ck_product_tariffs_price_positive",
        ),
        CheckConstraint(
            "installment_months IS NULL OR installment_months > 0",
            name="ck_product_tariffs_installment_months_positive",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        index=True,
    )
    tariff_id: Mapped[int] = mapped_column(
        ForeignKey("tariffs.id", ondelete="RESTRICT"),
        index=True,
    )
    price_with_tariff: Mapped[int | None] = mapped_column(default=None)
    installment_months: Mapped[int | None] = mapped_column(default=None)
    is_active: Mapped[bool] = mapped_column(default=True)

    product: Mapped[Product] = relationship(lazy="selectin")
    tariff: Mapped[Tariff] = relationship(lazy="selectin")
