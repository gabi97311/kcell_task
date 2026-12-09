from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.core.exceptions import AlreadyExistsError
from src.users.model import User, UserRole
from src.users.repo import UserRepo
from src.users.scheme import UserCreate
from src.users.service import UserService
from src.utils.hash import hasher


async def seed_admin(session: AsyncSession) -> User:
    settings = get_settings()
    admin_email = settings.admin.email.strip().lower()
    user_service = UserService(UserRepo(session))

    existing = await user_service.get_user_by_email(admin_email)
    if existing is not None:
        return existing

    password_hash = await hasher.hash(settings.admin.password.get_secret_value())
    try:
        return await user_service.create(
            UserCreate(
                email=admin_email,
                password_hash=password_hash,
                role=UserRole.ADMIN,
                is_active=True,
            )
        )
    except AlreadyExistsError:
        existing = await user_service.get_user_by_email(admin_email)
        if existing is None:
            raise
        return existing
