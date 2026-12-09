from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import (
    AlreadyExistsError,
    NotFoundError,
    RepositoryError,
)
from src.templates.model import PriceTagTemplate
from src.templates.scheme import TemplateCreate, TemplateUpdate


class TemplateRepo:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, data: TemplateCreate) -> PriceTagTemplate:
        template = PriceTagTemplate(**data.model_dump())
        self._session.add(template)
        try:
            await self._session.commit()
            await self._session.refresh(template)
            return template
        except IntegrityError as e:
            await self._session.rollback()
            raise AlreadyExistsError(
                f"Template with name '{data.name}' already exists"
            ) from e
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to create template: {e}") from e

    async def get_by_id(self, template_id: int) -> PriceTagTemplate | None:
        return await self._session.get(PriceTagTemplate, template_id)

    async def get_by_name(self, name: str) -> PriceTagTemplate | None:
        stmt = select(PriceTagTemplate).where(PriceTagTemplate.name == name)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(self, active_only: bool = False) -> list[PriceTagTemplate]:
        stmt = select(PriceTagTemplate).order_by(PriceTagTemplate.id)
        if active_only:
            stmt = stmt.where(PriceTagTemplate.is_active.is_(True))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(
        self, template_id: int, data: TemplateUpdate
    ) -> PriceTagTemplate:
        template = await self._session.get(PriceTagTemplate, template_id)
        if template is None:
            raise NotFoundError("Template", template_id)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(template, field, value)

        try:
            await self._session.commit()
            await self._session.refresh(template)
            return template
        except IntegrityError as e:
            await self._session.rollback()
            raise AlreadyExistsError(
                f"Template with name '{data.name}' already exists"
            ) from e
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to update template: {e}") from e

    async def deactivate(self, template_id: int) -> PriceTagTemplate:
        template = await self._session.get(PriceTagTemplate, template_id)
        if template is None:
            raise NotFoundError("Template", template_id)

        template.is_active = False
        try:
            await self._session.commit()
            await self._session.refresh(template)
            return template
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to deactivate template: {e}") from e
