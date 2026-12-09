from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TariffCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=1,
        max_length=100,
        description="Unique tariff name",
        examples=["Базовый 30 ГБ"],
    )
    minutes_to_other_networks: int = Field(
        ge=0,
        description="Minutes to other mobile networks",
        examples=[120],
    )
    internet_gb: int = Field(
        ge=0,
        description="Internet traffic volume in GB",
        examples=[30],
    )
    price_surcharge: int = Field(
        default=0,
        ge=0,
        description="Default surcharge added to product base price",
        examples=[0],
    )
    is_active: bool = True

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class TariffUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    minutes_to_other_networks: int | None = Field(default=None, ge=0)
    internet_gb: int | None = Field(default=None, ge=0)
    price_surcharge: int | None = Field(default=None, ge=0)
    is_active: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class TariffResponse(BaseModel):
    id: int
    name: str
    minutes_to_other_networks: int
    internet_gb: int
    price_surcharge: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
