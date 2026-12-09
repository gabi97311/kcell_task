from src.core.exceptions import DomainValidationError, NotFoundError
from src.templates.model import PriceTagTemplate
from src.templates.repo import TemplateRepo
from src.templates.scheme import (
    A4_HEIGHT_MM,
    A4_WIDTH_MM,
    TemplateCreate,
    TemplateUpdate,
)


class TemplateService:
    def __init__(self, repo: TemplateRepo):
        self._repo = repo

    async def create(self, data: TemplateCreate) -> PriceTagTemplate:
        return await self._repo.create(data)

    async def get_by_id(self, template_id: int) -> PriceTagTemplate:
        template = await self._repo.get_by_id(template_id)
        if template is None:
            raise NotFoundError("Template", template_id)
        return template

    async def get_by_name(self, name: str) -> PriceTagTemplate | None:
        return await self._repo.get_by_name(name.strip())

    async def get_all(self, active_only: bool = False) -> list[PriceTagTemplate]:
        return await self._repo.get_all(active_only=active_only)

    async def update(
        self, template_id: int, data: TemplateUpdate
    ) -> PriceTagTemplate:
        existing = await self.get_by_id(template_id)
        new_w = data.width_mm if data.width_mm is not None else existing.width_mm
        new_h = (
            data.height_mm if data.height_mm is not None else existing.height_mm
        )
        new_m = (
            data.margin_mm if data.margin_mm is not None else existing.margin_mm
        )
        if new_w + 2 * new_m > A4_WIDTH_MM or new_h + 2 * new_m > A4_HEIGHT_MM:
            raise DomainValidationError(
                "Updated template dimensions exceed A4 page size"
            )
        return await self._repo.update(template_id, data)

    async def deactivate(self, template_id: int) -> PriceTagTemplate:
        return await self._repo.deactivate(template_id)
