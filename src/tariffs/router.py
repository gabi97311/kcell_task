from fastapi import APIRouter, Query, status

from src.tariffs.scheme import TariffCreate, TariffResponse, TariffUpdate
from src.utils.dependencies import AdminUserDep, CurrentUserDep, ServiceDep

router = APIRouter(prefix="/tariffs", tags=["Tariffs"])


@router.get("", response_model=list[TariffResponse])
async def get_tariffs(
    service: ServiceDep,
    _user: CurrentUserDep,
    active_only: bool = Query(default=True),
):
    return await service.tariff.get_all(active_only=active_only)


@router.get("/{tariff_id}", response_model=TariffResponse)
async def get_tariff(
    tariff_id: int,
    service: ServiceDep,
    _user: CurrentUserDep,
):
    return await service.tariff.get_by_id(tariff_id)


@router.post(
    "",
    response_model=TariffResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_tariff(
    data: TariffCreate,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.tariff.create(data)


@router.patch("/{tariff_id}", response_model=TariffResponse)
async def update_tariff(
    tariff_id: int,
    data: TariffUpdate,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.tariff.update(tariff_id, data)


@router.delete("/{tariff_id}", response_model=TariffResponse)
async def deactivate_tariff(
    tariff_id: int,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.tariff.deactivate(tariff_id)
