from src.core.exceptions import NotFoundError
from src.tariffs.model import Tariff
from src.tariffs.repo import TariffRepo
from src.tariffs.scheme import TariffCreate, TariffUpdate


class TariffService:
    def __init__(self, repo: TariffRepo):
        self._repo = repo

    async def create(self, data: TariffCreate) -> Tariff:
        return await self._repo.create(data)

    async def get_by_id(self, tariff_id: int) -> Tariff:
        tariff = await self._repo.get_by_id(tariff_id)
        if tariff is None:
            raise NotFoundError("Tariff", tariff_id)
        return tariff

    async def get_all(self, active_only: bool = False) -> list[Tariff]:
        return await self._repo.get_all(active_only=active_only)

    async def update(self, tariff_id: int, data: TariffUpdate) -> Tariff:
        return await self._repo.update(tariff_id, data)

    async def deactivate(self, tariff_id: int) -> Tariff:
        return await self._repo.deactivate(tariff_id)
