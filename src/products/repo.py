from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    RepositoryError,
)
from src.products.model import Product
from src.products.scheme import ProductCreate, ProductUpdate


class ProductRepo:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, data: ProductCreate) -> Product:
        product = Product(**data.model_dump())
        self._session.add(product)
        try:
            await self._session.commit()
            await self._session.refresh(product)
            return product
        except IntegrityError as e:
            await self._session.rollback()
            raise AlreadyExistsError(
                f"Product with slug '{data.slug}' already exists"
            ) from e
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to create product: {e}") from e

    async def get_by_id(self, product_id: int) -> Product | None:
        return await self._session.get(Product, product_id)

    async def get_by_slug(self, slug: str) -> Product | None:
        stmt = select(Product).where(Product.slug == slug)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(self, active_only: bool = False) -> list[Product]:
        stmt = select(Product).order_by(Product.id)
        if active_only:
            stmt = stmt.where(Product.is_active.is_(True))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, product_id: int, data: ProductUpdate) -> Product:
        product = await self._session.get(Product, product_id)
        if product is None:
            raise NotFoundError("Product", product_id)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(product, field, value)

        try:
            await self._session.commit()
            await self._session.refresh(product)
            return product
        except IntegrityError as e:
            await self._session.rollback()
            raise AlreadyExistsError(
                f"Product with slug '{data.slug}' already exists"
            ) from e
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to update product: {e}") from e

    async def deactivate(self, product_id: int) -> Product:
        product = await self._session.get(Product, product_id)
        if product is None:
            raise NotFoundError("Product", product_id)

        product.is_active = False
        try:
            await self._session.commit()
            await self._session.refresh(product)
            return product
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to deactivate product: {e}") from e
