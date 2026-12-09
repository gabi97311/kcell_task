from pydantic import BaseModel, ConfigDict, Field, model_validator


class InlineInstallment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monthly_payment: int = Field(gt=0)
    months: int = Field(gt=0)


class InlineTariff(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=100)
    minutes_to_other_networks: int = Field(ge=0)
    internet_gb: int = Field(ge=0)


class InlineProductPayload(BaseModel):
    """Matches samples/products.json format for direct PDF generation."""

    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    name: str = Field(min_length=1, max_length=255)
    currency: str = Field(default="KZT", min_length=3, max_length=10)
    price_without_tariff: int = Field(gt=0)
    price_with_tariff: int | None = Field(default=None, gt=0)
    installment: InlineInstallment | None = None
    tariff: InlineTariff | None = None
    qr_data: str | None = Field(default=None, max_length=512)


class PriceTagPrintItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Source option 1: saved ProductTariff offer
    offer_id: int | None = Field(default=None, gt=0)

    # Source option 2: pick Product + optional Tariff directly
    product_id: int | None = Field(default=None, gt=0)
    tariff_id: int | None = Field(default=None, gt=0)
    price_with_tariff: int | None = Field(default=None, gt=0)
    installment_months: int | None = Field(default=None, gt=0)

    # Source option 3: raw JSON product payload
    product: InlineProductPayload | None = None

    # Optional QR link override for this print job
    qr_data: str | None = Field(default=None, max_length=512)
    copies: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def validate_source(self) -> "PriceTagPrintItem":
        sources = sum(
            [
                self.offer_id is not None,
                self.product_id is not None,
                self.product is not None,
            ]
        )
        if sources != 1:
            raise ValueError(
                "Specify exactly one of: offer_id, product_id, or product"
            )
        return self


class GeneratePdfRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    template_id: int = Field(gt=0)
    items: list[PriceTagPrintItem] = Field(min_length=1)
