from fastapi import APIRouter, Query, status

from src.templates.scheme import (
    TemplateCreate,
    TemplateResponse,
    TemplateUpdate,
)
from src.utils.dependencies import AdminUserDep, CurrentUserDep, ServiceDep

router = APIRouter(prefix="/templates", tags=["Templates"])


@router.get("", response_model=list[TemplateResponse])
async def get_templates(
    service: ServiceDep,
    _user: CurrentUserDep,
    active_only: bool = Query(default=True),
):
    return await service.template.get_all(active_only=active_only)


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: int,
    service: ServiceDep,
    _user: CurrentUserDep,
):
    return await service.template.get_by_id(template_id)


@router.post(
    "",
    response_model=TemplateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_template(
    data: TemplateCreate,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.template.create(data)


@router.patch("/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: int,
    data: TemplateUpdate,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.template.update(template_id, data)


@router.delete("/{template_id}", response_model=TemplateResponse)
async def deactivate_template(
    template_id: int,
    service: ServiceDep,
    _admin: AdminUserDep,
):
    return await service.template.deactivate(template_id)
