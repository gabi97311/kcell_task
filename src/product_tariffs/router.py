from fastapi import APIRouter, Query, status

from src.product_tariffs.scheme import (
    ProductTariffCreate,
    ProductTariffResponse,
    ProductTariffUpdate,
    PublicProductPageResponse,
)
from src.utils.dependencies import AdminUserDep, CurrentUserDep, ServiceDep

router = APIRouter(prefix="/product-tariffs", tags=["Product Tariffs"])
public_router = APIRouter(prefix="/public", tags=["Public"])


@public_router.get(
    "/products/{slug}",
    response_model=PublicProductPageResponse,
)
async def get_public_product_page(
    slug: str,
    service: ServiceDep,
):
    product, offers = await service.product_tariff.get_public_product_with_offers(
        slug
    )
    return PublicProductPageResponse(product=product, offers=offers)


@router.get("", response_model=list[ProductTariffResponse])
async def get_product_tariffs(
    service: ServiceDep,
    _user: CurrentUserDep,
    product_id: int | None = Query(default=None, gt=0),
    active_only: bool = Query(default=True),
):
    return await service.product_tariff.get_all(
        product_id=product_id,
        active_only=active_only,
    )


@router.get("/{offer_id}", response_model=ProductTariffResponse)
async def get_product_tariff(
    offer_id: int,
    service: ServiceDep,
    _user: CurrentUserDep,
):
    return await service.product_tariff.get_by_id(offer_id)


@router.post(
    "",
    response_model=ProductTariffResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_product_tariff(
    data: ProductTariffCreate,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.product_tariff.create(data)


@router.patch("/{offer_id}", response_model=ProductTariffResponse)
async def update_product_tariff(
    offer_id: int,
    data: ProductTariffUpdate,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.product_tariff.update(offer_id, data)


@router.delete("/{offer_id}", response_model=ProductTariffResponse)
async def delete_product_tariff(
    offer_id: int,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.product_tariff.delete(offer_id)
