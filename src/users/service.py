from src.users.model import User
from src.users.repo import UserRepo
from src.users.scheme import UserCreate


class UserService:
    def __init__(self, repo: UserRepo):
        self._repo = repo

    async def get_user_by_id(self, user_id: int) -> User | None:
        return await self._repo.get_user_by_id(user_id)

    async def get_user_by_email(self, email: str) -> User | None:
        return await self._repo.get_by_email(email.strip().lower())

    async def create(self, user_create: UserCreate) -> User:
        return await self._repo.create(user_create)

    async def get_users(self) -> list[User]:
        return await self._repo.get_users()
