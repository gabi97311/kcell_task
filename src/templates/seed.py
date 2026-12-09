import json

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.core.exceptions import AlreadyExistsError
from src.templates.repo import TemplateRepo
from src.templates.scheme import TemplateCreate
from src.templates.service import TemplateService


async def seed_templates(session: AsyncSession) -> int:
    seed_dir = get_settings().render.templates_seed_dir
    if not seed_dir.exists():
        return 0

    service = TemplateService(TemplateRepo(session))
    created_count = 0

    for path in sorted(seed_dir.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        template_data = TemplateCreate.model_validate(raw)
        existing = await service.get_by_name(template_data.name)
        if existing is not None:
            continue
        try:
            await service.create(template_data)
            created_count += 1
        except AlreadyExistsError:
            continue

    return created_count
