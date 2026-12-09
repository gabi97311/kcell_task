from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base import Base, TimestampMixin


class Tariff(TimestampMixin, Base):
    __tablename__ = "tariffs"
    __table_args__ = (
        CheckConstraint(
            "minutes_to_other_networks >= 0",
            name="ck_tariffs_minutes_non_negative",
        ),
        CheckConstraint(
            "internet_gb >= 0",
            name="ck_tariffs_internet_non_negative",
        ),
        CheckConstraint(
            "price_surcharge >= 0",
            name="ck_tariffs_surcharge_non_negative",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    minutes_to_other_networks: Mapped[int]
    internet_gb: Mapped[int]
    price_surcharge: Mapped[int] = mapped_column(default=0)
    is_active: Mapped[bool] = mapped_column(default=True)
