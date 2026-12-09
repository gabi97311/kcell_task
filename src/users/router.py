from fastapi import APIRouter

from src.users.scheme import UserResponse
from src.utils.dependencies import AdminUserDep, CurrentUserDep, ServiceDep

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: CurrentUserDep):
    return current_user


@router.get("", response_model=list[UserResponse])
async def get_users(service: ServiceDep, _admin: AdminUserDep):
    return await service.user.get_users()
