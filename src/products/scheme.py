from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str = Field(
        min_length=1,
        max_length=150,
        pattern=SLUG_PATTERN,
        description="Unique URL-safe product identifier",
        examples=["samsung-galaxy-s25-fe-128-white"],
    )
    name: str = Field(
        min_length=1,
        max_length=255,
        description="Product display name for price tags",
        examples=["Samsung Galaxy S25 FE 5G White, 128 GB"],
    )
    currency: str = Field(
        default="KZT",
        min_length=3,
        max_length=10,
        description="Currency code",
        examples=["KZT"],
    )
    price_without_tariff: int = Field(
        gt=0,
        description="Base product price without tariff",
        examples=[414990],
    )
    qr_data: str | None = Field(
        default=None,
        max_length=512,
        description="Optional URL or payload encoded into the price tag QR code",
        examples=["https://activ.kz/shop/shorturl/yvFZiX/"],
    )
    is_active: bool = True

    @field_validator("slug", mode="before")
    @classmethod
    def normalize_slug(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("qr_data", mode="before")
    @classmethod
    def normalize_qr_data(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped if stripped else None
        return value

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str | None = Field(
        default=None, min_length=1, max_length=150, pattern=SLUG_PATTERN
    )
    name: str | None = Field(default=None, min_length=1, max_length=255)
    currency: str | None = Field(default=None, min_length=3, max_length=10)
    price_without_tariff: int | None = Field(default=None, gt=0)
    qr_data: str | None = Field(default=None, max_length=512)
    is_active: bool | None = None

    @field_validator("slug", mode="before")
    @classmethod
    def normalize_slug(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("qr_data", mode="before")
    @classmethod
    def normalize_qr_data(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped if stripped else None
        return value

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class ProductResponse(BaseModel):
    id: int
    slug: str
    name: str
    currency: str
    price_without_tariff: int
    qr_data: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
