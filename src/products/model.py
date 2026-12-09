from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base import Base, TimestampMixin


class Product(TimestampMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint(
            "price_without_tariff > 0",
            name="ck_products_price_positive",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    currency: Mapped[str] = mapped_column(String(10), default="KZT")
    price_without_tariff: Mapped[int]
    qr_data: Mapped[str | None] = mapped_column(String(512), nullable=True, default=None)
    is_active: Mapped[bool] = mapped_column(default=True)
