import asyncio

from src.core.config import get_settings
from src.core.exceptions import DomainValidationError
from src.price_tags.scheme import GeneratePdfRequest, PriceTagPrintItem
from src.product_tariffs.service import (
    ProductTariffService,
    calculate_installment,
    calculate_price_with_tariff,
)
from src.products.service import ProductService
from src.rendering.pdf import TagRenderItem, render_price_tags_pdf
from src.rendering.qr import generate_qr_png_bytes
from src.tariffs.service import TariffService
from src.templates.scheme import TemplateResponse
from src.templates.service import TemplateService

def _default_product_qr_url(slug: str) -> str:
    base = get_settings().render.public_frontend_url.rstrip("/")
    return f"{base}/p/{slug}"


class PriceTagService:
    def __init__(
        self,
        template_service: TemplateService,
        product_service: ProductService,
        tariff_service: TariffService,
        offer_service: ProductTariffService,
    ):
        self._template_service = template_service
        self._product_service = product_service
        self._tariff_service = tariff_service
        self._offer_service = offer_service

    async def _resolve_item(self, item: PriceTagPrintItem) -> TagRenderItem:
        if item.offer_id is not None:
            offer = await self._offer_service.get_by_id(item.offer_id)
            qr_data = (
                item.qr_data
                or offer.product.qr_data
                or _default_product_qr_url(offer.product.slug)
            )
            return TagRenderItem(
                name=offer.product.name,
                currency=offer.product.currency,
                price_without_tariff=offer.price_without_tariff,
                price_with_tariff=offer.price_with_tariff,
                installment_monthly=(
                    offer.installment.monthly_payment
                    if offer.installment is not None
                    else None
                ),
                installment_months=(
                    offer.installment.months
                    if offer.installment is not None
                    else None
                ),
                tariff_name=offer.tariff.name,
                tariff_minutes=offer.tariff.minutes_to_other_networks,
                tariff_internet_gb=offer.tariff.internet_gb,
                qr_data=qr_data,
            )

        if item.product_id is not None:
            product = await self._product_service.get_by_id(item.product_id)
            tariff = (
                await self._tariff_service.get_by_id(item.tariff_id)
                if item.tariff_id is not None
                else None
            )

            if tariff is not None:
                effective_price = calculate_price_with_tariff(
                    price_without_tariff=product.price_without_tariff,
                    price_surcharge=tariff.price_surcharge,
                    price_override=item.price_with_tariff,
                )
            else:
                effective_price = (
                    item.price_with_tariff
                    if item.price_with_tariff is not None
                    else product.price_without_tariff
                )

            installment = calculate_installment(
                price=effective_price,
                months=item.installment_months,
            )
            qr_data = (
                item.qr_data
                or product.qr_data
                or _default_product_qr_url(product.slug)
            )
            return TagRenderItem(
                name=product.name,
                currency=product.currency,
                price_without_tariff=product.price_without_tariff,
                price_with_tariff=effective_price,
                installment_monthly=(
                    installment.monthly_payment
                    if installment is not None
                    else None
                ),
                installment_months=(
                    installment.months if installment is not None else None
                ),
                tariff_name=tariff.name if tariff is not None else None,
                tariff_minutes=(
                    tariff.minutes_to_other_networks
                    if tariff is not None
                    else None
                ),
                tariff_internet_gb=(
                    tariff.internet_gb if tariff is not None else None
                ),
                qr_data=qr_data,
            )

        assert item.product is not None
        raw = item.product
        return TagRenderItem(
            name=raw.name,
            currency=raw.currency,
            price_without_tariff=raw.price_without_tariff,
            price_with_tariff=(
                raw.price_with_tariff
                if raw.price_with_tariff is not None
                else raw.price_without_tariff
            ),
            installment_monthly=(
                raw.installment.monthly_payment
                if raw.installment is not None
                else None
            ),
            installment_months=(
                raw.installment.months if raw.installment is not None else None
            ),
            tariff_name=raw.tariff.name if raw.tariff is not None else None,
            tariff_minutes=(
                raw.tariff.minutes_to_other_networks
                if raw.tariff is not None
                else None
            ),
            tariff_internet_gb=(
                raw.tariff.internet_gb if raw.tariff is not None else None
            ),
            qr_data=item.qr_data or raw.qr_data,
        )

    async def generate_pdf(self, request: GeneratePdfRequest) -> bytes:
        render_settings = get_settings().render

        total_tags = 0
        for item in request.items:
            if item.copies > render_settings.max_copies_per_item:
                raise DomainValidationError(
                    f"Copies per item ({item.copies}) exceeds limit "
                    f"({render_settings.max_copies_per_item})"
                )
            total_tags += item.copies

        if total_tags > render_settings.max_tags_per_request:
            raise DomainValidationError(
                f"Total tags ({total_tags}) exceeds limit "
                f"({render_settings.max_tags_per_request})"
            )

        template_model = await self._template_service.get_by_id(
            request.template_id
        )
        if not template_model.is_active:
            raise DomainValidationError(
                f"Template {request.template_id} is inactive"
            )
        template_dto = TemplateResponse.model_validate(template_model)

        resolved_items: list[tuple[TagRenderItem, int]] = []
        for item in request.items:
            render_item = await self._resolve_item(item)
            resolved_items.append((render_item, item.copies))

        return await asyncio.to_thread(
            render_price_tags_pdf,
            template_dto,
            resolved_items,
            render_settings.fonts_dir,
        )

    async def generate_qr_png(self, data: str) -> bytes:
        cleaned = data.strip()
        if not cleaned:
            raise DomainValidationError("QR data cannot be empty")
        return await asyncio.to_thread(generate_qr_png_bytes, cleaned)
