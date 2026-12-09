from typing import Any

from sqlalchemy import JSON, CheckConstraint, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.base import Base, TimestampMixin


class PriceTagTemplate(TimestampMixin, Base):
    __tablename__ = "templates"
    __table_args__ = (
        CheckConstraint(
            "width_mm > 0 AND width_mm <= 210",
            name="ck_templates_width_mm",
        ),
        CheckConstraint(
            "height_mm > 0 AND height_mm <= 297",
            name="ck_templates_height_mm",
        ),
        CheckConstraint("margin_mm >= 0", name="ck_templates_margin_mm"),
        CheckConstraint("gap_mm >= 0", name="ck_templates_gap_mm"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(
        String(255), nullable=True, default=None
    )
    width_mm: Mapped[float] = mapped_column(Float)
    height_mm: Mapped[float] = mapped_column(Float)
    margin_mm: Mapped[float] = mapped_column(Float, default=5.0)
    gap_mm: Mapped[float] = mapped_column(Float, default=3.0)
    background_color: Mapped[str] = mapped_column(String(20), default="#FFFFFF")
    border_color: Mapped[str] = mapped_column(String(20), default="#111827")
    elements: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(default=True)
