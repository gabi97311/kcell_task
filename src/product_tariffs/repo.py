from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    RepositoryError,
)
from src.product_tariffs.model import ProductTariff
from src.product_tariffs.scheme import ProductTariffCreate, ProductTariffUpdate
from src.products.model import Product
from src.tariffs.model import Tariff


class ProductTariffRepo:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, data: ProductTariffCreate) -> ProductTariff:
        offer = ProductTariff(**data.model_dump())
        self._session.add(offer)
        try:
            await self._session.commit()
            loaded = await self.get_by_id(offer.id)
            assert loaded is not None
            return loaded
        except IntegrityError as e:
            await self._session.rollback()
            raise AlreadyExistsError(
                f"Tariff {data.tariff_id} is already linked to product {data.product_id}"
            ) from e
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(
                f"Failed to create product-tariff link: {e}"
            ) from e

    async def get_by_id(self, offer_id: int) -> ProductTariff | None:
        stmt = (
            select(ProductTariff)
            .options(
                selectinload(ProductTariff.product),
                selectinload(ProductTariff.tariff),
            )
            .where(ProductTariff.id == offer_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        *,
        product_id: int | None = None,
        active_only: bool = True,
    ) -> list[ProductTariff]:
        stmt = (
            select(ProductTariff)
            .join(ProductTariff.product)
            .join(ProductTariff.tariff)
            .options(
                selectinload(ProductTariff.product),
                selectinload(ProductTariff.tariff),
            )
            .order_by(ProductTariff.id)
        )
        if product_id is not None:
            stmt = stmt.where(ProductTariff.product_id == product_id)
        if active_only:
            stmt = stmt.where(
                ProductTariff.is_active.is_(True),
                Product.is_active.is_(True),
                Tariff.is_active.is_(True),
            )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(
        self, offer_id: int, data: ProductTariffUpdate
    ) -> ProductTariff:
        offer = await self.get_by_id(offer_id)
        if offer is None:
            raise NotFoundError("ProductTariff", offer_id)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(offer, field, value)

        try:
            await self._session.commit()
            loaded = await self.get_by_id(offer.id)
            assert loaded is not None
            return loaded
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(
                f"Failed to update product-tariff link: {e}"
            ) from e

    async def delete(self, offer_id: int) -> ProductTariff:
        offer = await self.get_by_id(offer_id)
        if offer is None:
            raise NotFoundError("ProductTariff", offer_id)

        try:
            await self._session.delete(offer)
            await self._session.commit()
            return offer
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(
                f"Failed to delete product-tariff link: {e}"
            ) from e
