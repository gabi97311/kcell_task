from fastapi import APIRouter, Query, status

from src.products.scheme import ProductCreate, ProductResponse, ProductUpdate
from src.utils.dependencies import AdminUserDep, CurrentUserDep, ServiceDep

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=list[ProductResponse])
async def get_products(
    service: ServiceDep,
    _user: CurrentUserDep,
    active_only: bool = Query(default=True),
):
    return await service.product.get_all(active_only=active_only)


@router.get("/by-slug/{slug}", response_model=ProductResponse)
async def get_product_by_slug(
    slug: str,
    service: ServiceDep,
    _user: CurrentUserDep,
):
    return await service.product.get_by_slug(slug)


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    service: ServiceDep,
    _user: CurrentUserDep,
):
    return await service.product.get_by_id(product_id)


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_product(
    data: ProductCreate,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.product.create(data)


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.product.update(product_id, data)


@router.delete("/{product_id}", response_model=ProductResponse)
async def deactivate_product(
    product_id: int,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.product.deactivate(product_id)
