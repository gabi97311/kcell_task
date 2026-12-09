from src.core.exceptions import NotFoundError
from src.products.model import Product
from src.products.repo import ProductRepo
from src.products.scheme import ProductCreate, ProductUpdate


class ProductService:
    def __init__(self, repo: ProductRepo):
        self._repo = repo

    async def create(self, data: ProductCreate) -> Product:
        return await self._repo.create(data)

    async def get_by_id(self, product_id: int) -> Product:
        product = await self._repo.get_by_id(product_id)
        if product is None:
            raise NotFoundError("Product", product_id)
        return product

    async def get_by_slug(self, slug: str) -> Product:
        normalized = slug.strip().lower()
        product = await self._repo.get_by_slug(normalized)
        if product is None:
            raise NotFoundError("Product", normalized)
        return product

    async def get_all(self, active_only: bool = False) -> list[Product]:
        return await self._repo.get_all(active_only=active_only)

    async def update(self, product_id: int, data: ProductUpdate) -> Product:
        return await self._repo.update(product_id, data)

    async def deactivate(self, product_id: int) -> Product:
        return await self._repo.deactivate(product_id)
