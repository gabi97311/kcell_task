import math

from src.core.exceptions import DomainValidationError, NotFoundError
from src.product_tariffs.model import ProductTariff
from src.product_tariffs.repo import ProductTariffRepo
from src.product_tariffs.scheme import (
    InstallmentInfo,
    ProductTariffCreate,
    ProductTariffResponse,
    ProductTariffUpdate,
)
from src.products.scheme import ProductResponse
from src.products.service import ProductService
from src.tariffs.scheme import TariffResponse
from src.tariffs.service import TariffService


def calculate_price_with_tariff(
    price_without_tariff: int,
    price_surcharge: int,
    price_override: int | None = None,
) -> int:
    if price_override is not None:
        return price_override
    return price_without_tariff + price_surcharge


def calculate_installment(
    price: int,
    months: int | None,
) -> InstallmentInfo | None:
    if months is None:
        return None
    if months <= 0:
        raise DomainValidationError("Installment months must be positive")
    return InstallmentInfo(
        monthly_payment=math.ceil(price / months),
        months=months,
    )


def build_product_tariff_response(offer: ProductTariff) -> ProductTariffResponse:
    effective_price = calculate_price_with_tariff(
        price_without_tariff=offer.product.price_without_tariff,
        price_surcharge=offer.tariff.price_surcharge,
        price_override=offer.price_with_tariff,
    )
    installment = calculate_installment(
        price=effective_price,
        months=offer.installment_months,
    )
    return ProductTariffResponse(
        id=offer.id,
        product_id=offer.product_id,
        tariff_id=offer.tariff_id,
        is_active=offer.is_active,
        product=ProductResponse.model_validate(offer.product),
        tariff=TariffResponse.model_validate(offer.tariff),
        price_without_tariff=offer.product.price_without_tariff,
        price_with_tariff=effective_price,
        installment=installment,
        created_at=offer.created_at,
        updated_at=offer.updated_at,
    )


class ProductTariffService:
    def __init__(
        self,
        repo: ProductTariffRepo,
        product_service: ProductService,
        tariff_service: TariffService,
    ):
        self._repo = repo
        self._product_service = product_service
        self._tariff_service = tariff_service

    async def create(self, data: ProductTariffCreate) -> ProductTariffResponse:
        product = await self._product_service.get_by_id(data.product_id)
        if not product.is_active:
            raise DomainValidationError(
                f"Product {data.product_id} is inactive"
            )

        tariff = await self._tariff_service.get_by_id(data.tariff_id)
        if not tariff.is_active:
            raise DomainValidationError(
                f"Tariff {data.tariff_id} is inactive"
            )

        offer = await self._repo.create(data)
        return build_product_tariff_response(offer)

    async def get_by_id(self, offer_id: int) -> ProductTariffResponse:
        offer = await self._repo.get_by_id(offer_id)
        if offer is None:
            raise NotFoundError("ProductTariff", offer_id)
        return build_product_tariff_response(offer)

    async def get_all(
        self,
        *,
        product_id: int | None = None,
        active_only: bool = True,
    ) -> list[ProductTariffResponse]:
        offers = await self._repo.get_all(
            product_id=product_id,
            active_only=active_only,
        )
        return [build_product_tariff_response(offer) for offer in offers]

    async def update(
        self,
        offer_id: int,
        data: ProductTariffUpdate,
    ) -> ProductTariffResponse:
        offer = await self._repo.update(offer_id, data)
        return build_product_tariff_response(offer)

    async def delete(self, offer_id: int) -> ProductTariffResponse:
        offer = await self._repo.delete(offer_id)
        return build_product_tariff_response(offer)

    async def get_public_product_with_offers(
        self, slug: str
    ) -> tuple[ProductResponse, list[ProductTariffResponse]]:
        product = await self._product_service.get_by_slug(slug)
        if not product.is_active:
            raise NotFoundError("Product", slug)
        offers = await self.get_all(product_id=product.id, active_only=True)
        return ProductResponse.model_validate(product), offers
