from src.core.base import TimestampMixin, Base
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

class Tariff(TimestampMixin, Base):
    __tablename__ = "tariffs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    minutes_to_other_networks: Mapped[int]
    internet_gb: Mapped[int]