from functools import cached_property
from typing import Annotated

import jwt
from fastapi import Cookie, Depends, HTTPException, status

from src.auth.service import AuthService
from src.core.base import AsyncSessionDep
from src.price_tags.service import PriceTagService
from src.product_tariffs.repo import ProductTariffRepo
from src.product_tariffs.service import ProductTariffService
from src.products.repo import ProductRepo
from src.products.service import ProductService
from src.tariffs.repo import TariffRepo
from src.tariffs.service import TariffService
from src.templates.repo import TemplateRepo
from src.templates.service import TemplateService
from src.users.model import User, UserRole
from src.users.repo import UserRepo
from src.users.service import UserService
from src.utils import jwt as jwt_utils
from src.utils.jwt import TOKEN_TYPE_CLAIM, TokenType


class ServicesContainer:
    def __init__(self, session: AsyncSessionDep):
        self.session = session

    @cached_property
    def user(self) -> UserService:
        return UserService(UserRepo(self.session))

    @cached_property
    def auth_service(self) -> AuthService:
        return AuthService(self.user)

    @cached_property
    def tariff(self) -> TariffService:
        return TariffService(TariffRepo(self.session))

    @cached_property
    def product(self) -> ProductService:
        return ProductService(ProductRepo(self.session))

    @cached_property
    def product_tariff(self) -> ProductTariffService:
        return ProductTariffService(
            repo=ProductTariffRepo(self.session),
            product_service=self.product,
            tariff_service=self.tariff,
        )

    @cached_property
    def template(self) -> TemplateService:
        return TemplateService(TemplateRepo(self.session))

    @cached_property
    def price_tag(self) -> PriceTagService:
        return PriceTagService(
            template_service=self.template,
            product_service=self.product,
            tariff_service=self.tariff,
            offer_service=self.product_tariff,
        )


ServiceDep = Annotated[ServicesContainer, Depends(ServicesContainer)]


async def get_current_user(
    services: ServiceDep,
    token: str | None = Cookie(default=None, alias="access_token"),
) -> User:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    try:
        payload = jwt_utils.decode_jwt(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    if payload.get(TOKEN_TYPE_CLAIM) != TokenType.ACCESS.value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    raw_sub = payload.get("sub")
    if raw_sub is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    try:
        user_id = int(raw_sub)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    user = await services.user.get_user_by_id(user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


async def require_admin(current_user: CurrentUserDep) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user


AdminUserDep = Annotated[User, Depends(require_admin)]
