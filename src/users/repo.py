from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import AlreadyExistsError, RepositoryError
from src.users.model import User
from src.users.scheme import UserCreate


class UserRepo:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, user_create: UserCreate) -> User:
        user = User(**user_create.model_dump())
        self._session.add(user)
        try:
            await self._session.commit()
            await self._session.refresh(user)
            return user
        except IntegrityError as e:
            await self._session.rollback()
            raise AlreadyExistsError(
                f"User with email '{user_create.email}' already exists"
            ) from e
        except SQLAlchemyError as e:
            await self._session.rollback()
            raise RepositoryError(f"Failed to create user: {e}") from e

    async def get_user_by_id(self, user_id: int) -> User | None:
        return await self._session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_users(self) -> list[User]:
        stmt = select(User).order_by(User.id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
