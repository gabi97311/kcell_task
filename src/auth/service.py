from src.auth.scheme import LoginScheme, RegisterScheme, TokenInfo
from src.core.exceptions import InvalidCredentialsException
from src.users.model import User, UserRole
from src.users.scheme import UserCreate
from src.users.service import UserService
from src.utils import jwt as jwt_utils
from src.utils.hash import DUMMY_PASSWORD_HASH, hasher


class AuthService:
    def __init__(self, user_service: UserService):
        self._user_service = user_service

    async def register(self, register_data: RegisterScheme) -> User:
        email = str(register_data.email).strip().lower()
        password_hash = await hasher.hash(register_data.password)

        user_create = UserCreate(
            email=email,
            password_hash=password_hash,
            role=UserRole.USER,
            is_active=True,
        )
        return await self._user_service.create(user_create)

    async def login(self, login_data: LoginScheme) -> TokenInfo:
        email = str(login_data.email).strip().lower()
        user = await self._user_service.get_user_by_email(email)

        if user is None:
            await hasher.verify(DUMMY_PASSWORD_HASH, login_data.password)
            raise InvalidCredentialsException()

        is_valid = await hasher.verify(user.password_hash, login_data.password)
        if not is_valid or not user.is_active:
            raise InvalidCredentialsException()

        access_token = jwt_utils.create_access_token(user)
        return TokenInfo(access_token=access_token)
