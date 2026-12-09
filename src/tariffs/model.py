# app/tariffs/models.py
from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base import Base, TimestampMixin

class Tariff(TimestampMixin, Base):
    __tablename__ = "tariffs"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    minutes_to_other_networks: Mapped[int]
    internet_gb: Mapped[int]
    price_surcharge: Mapped[int] = mapped_column(default=0)