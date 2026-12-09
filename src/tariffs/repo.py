from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    RepositoryError,
)
from src.tariffs.model import Tariff
from src.tariffs.scheme import TariffCreate, TariffUpdate


class TariffRepo:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, data: TariffCreate) -> Tariff:
        tariff = Tariff(**data.model_dump())
        self._session.add(tariff)
        try:
            await self._session.commit()
            await self._session.refresh(tariff)
            return tariff
        except IntegrityError as e:
            await self._session.rollback()
            raise AlreadyExistsError(
                f"Tariff with name '{data.name}' already exists"
            ) from e
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to create tariff: {e}") from e

    async def get_by_id(self, tariff_id: int) -> Tariff | None:
        return await self._session.get(Tariff, tariff_id)

    async def get_all(self, active_only: bool = False) -> list[Tariff]:
        stmt = select(Tariff).order_by(Tariff.id)
        if active_only:
            stmt = stmt.where(Tariff.is_active.is_(True))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, tariff_id: int, data: TariffUpdate) -> Tariff:
        tariff = await self._session.get(Tariff, tariff_id)
        if tariff is None:
            raise NotFoundError("Tariff", tariff_id)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(tariff, field, value)

        try:
            await self._session.commit()
            await self._session.refresh(tariff)
            return tariff
        except IntegrityError as e:
            await self._session.rollback()
            raise AlreadyExistsError(
                f"Tariff with name '{data.name}' already exists"
            ) from e
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to update tariff: {e}") from e

    async def deactivate(self, tariff_id: int) -> Tariff:
        tariff = await self._session.get(Tariff, tariff_id)
        if tariff is None:
            raise NotFoundError("Tariff", tariff_id)

        tariff.is_active = False
        try:
            await self._session.commit()
            await self._session.refresh(tariff)
            return tariff
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to deactivate tariff: {e}") from e
