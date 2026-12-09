from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

HEX_COLOR_PATTERN = r"^#[0-9A-Fa-f]{6}$"
A4_WIDTH_MM = 210.0
A4_HEIGHT_MM = 297.0


class RectElement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["rect"] = "rect"
    x_mm: float = Field(ge=0)
    y_mm: float = Field(ge=0)
    width_mm: float = Field(gt=0)
    height_mm: float = Field(gt=0)
    fill_color: str = Field(default="#652D86", pattern=HEX_COLOR_PATTERN)
    stroke_color: str | None = Field(default=None, pattern=HEX_COLOR_PATTERN)
    radius_mm: float = Field(default=0.0, ge=0)


class TextElement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["text"] = "text"
    x_mm: float = Field(ge=0)
    y_mm: float = Field(ge=0)
    width_mm: float = Field(gt=0)
    height_mm: float = Field(gt=0)
    template: str = Field(min_length=1, max_length=300)
    font_size: float = Field(default=10.0, ge=4.0, le=72.0)
    color: str = Field(default="#111827", pattern=HEX_COLOR_PATTERN)
    align: Literal["left", "center", "right"] = "left"
    bold: bool = False
    hide_if_empty: bool = True


class QrElement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["qr"] = "qr"
    x_mm: float = Field(ge=0)
    y_mm: float = Field(ge=0)
    size_mm: float = Field(gt=5.0, le=120.0)
    field: str = Field(default="qr_data", min_length=1, max_length=64)


TemplateElement = Annotated[
    RectElement | TextElement | QrElement,
    Field(discriminator="type"),
]


class TemplateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    width_mm: float = Field(gt=10.0, le=A4_WIDTH_MM)
    height_mm: float = Field(gt=10.0, le=A4_HEIGHT_MM)
    margin_mm: float = Field(default=5.0, ge=0.0, le=50.0)
    gap_mm: float = Field(default=3.0, ge=0.0, le=30.0)
    background_color: str = Field(default="#FFFFFF", pattern=HEX_COLOR_PATTERN)
    border_color: str = Field(default="#111827", pattern=HEX_COLOR_PATTERN)
    elements: list[TemplateElement] = Field(min_length=1)
    is_active: bool = True

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @model_validator(mode="after")
    def validate_fits_on_a4(self) -> "TemplateCreate":
        if self.width_mm + 2 * self.margin_mm > A4_WIDTH_MM:
            raise ValueError(
                f"Tag width + margins exceeds A4 width ({A4_WIDTH_MM} mm)"
            )
        if self.height_mm + 2 * self.margin_mm > A4_HEIGHT_MM:
            raise ValueError(
                f"Tag height + margins exceeds A4 height ({A4_HEIGHT_MM} mm)"
            )
        return self


class TemplateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    width_mm: float | None = Field(default=None, gt=10.0, le=A4_WIDTH_MM)
    height_mm: float | None = Field(default=None, gt=10.0, le=A4_HEIGHT_MM)
    margin_mm: float | None = Field(default=None, ge=0.0, le=50.0)
    gap_mm: float | None = Field(default=None, ge=0.0, le=30.0)
    background_color: str | None = Field(default=None, pattern=HEX_COLOR_PATTERN)
    border_color: str | None = Field(default=None, pattern=HEX_COLOR_PATTERN)
    elements: list[TemplateElement] | None = Field(default=None, min_length=1)
    is_active: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class TemplateResponse(BaseModel):
    id: int
    name: str
    description: str | None
    width_mm: float
    height_mm: float
    margin_mm: float
    gap_mm: float
    background_color: str
    border_color: str
    elements: list[TemplateElement]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
