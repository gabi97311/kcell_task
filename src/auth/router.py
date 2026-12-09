from fastapi import APIRouter, Response, status

from src.auth.scheme import LoginScheme, MessageResponse, RegisterScheme
from src.core.config import get_settings
from src.utils.dependencies import ServiceDep
from src.users.scheme import UserResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(service: ServiceDep, register_data: RegisterScheme):
    return await service.auth_service.register(register_data)


@router.post("/login", response_model=MessageResponse)
async def login(
    service: ServiceDep,
    response: Response,
    login_data: LoginScheme,
):
    token_info = await service.auth_service.login(login_data)
    settings = get_settings()

    response.set_cookie(
        key="access_token",
        value=token_info.access_token,
        httponly=True,
        secure=settings.is_prod,
        samesite="lax",
        max_age=settings.jwt.access_token_expire_mins * 60,
    )

    return MessageResponse(message="Successful, token has been saved in cookies")


@router.post("/logout", response_model=MessageResponse)
async def logout(response: Response):
    settings = get_settings()
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=settings.is_prod,
        samesite="lax",
    )
    return MessageResponse(message="Logged out successfully")
