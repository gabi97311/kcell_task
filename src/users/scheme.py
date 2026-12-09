from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from src.users.model import UserRole


class UserCreate(BaseModel):
    email: EmailStr = Field(max_length=255)
    password_hash: str = Field(min_length=1, max_length=255)
    role: UserRole = UserRole.USER
    is_active: bool = True


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
