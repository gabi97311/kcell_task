from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from src.products.scheme import ProductResponse
from src.tariffs.scheme import TariffResponse


class InstallmentInfo(BaseModel):
    monthly_payment: int
    months: int


class ProductTariffCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: int = Field(gt=0)
    tariff_id: int = Field(gt=0)
    price_with_tariff: int | None = Field(
        default=None,
        gt=0,
        description=(
            "Optional explicit price with tariff. "
            "When omitted, calculated as product.price_without_tariff + tariff.price_surcharge."
        ),
    )
    installment_months: int | None = Field(
        default=None,
        gt=0,
        description="Installment duration in months (e.g. 6, 12, 24)",
        examples=[6],
    )
    is_active: bool = True


class ProductTariffUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    price_with_tariff: int | None = Field(default=None, gt=0)
    installment_months: int | None = Field(default=None, gt=0)
    is_active: bool | None = None


class ProductTariffResponse(BaseModel):
    id: int
    product_id: int
    tariff_id: int
    is_active: bool
    product: ProductResponse
    tariff: TariffResponse
    price_without_tariff: int
    price_with_tariff: int
    installment: InstallmentInfo | None
    created_at: datetime
    updated_at: datetime


class PublicProductPageResponse(BaseModel):
    product: ProductResponse
    offers: list[ProductTariffResponse]
