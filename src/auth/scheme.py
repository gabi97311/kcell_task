from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterScheme(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(
        max_length=255,
        description="User email address",
        examples=["user@example.com"],
    )
    password: str = Field(
        max_length=128,
        description="Plaintext password (will be hashed)",
        examples=["StrongP@ssw0rd!"],
    )

    @field_validator("email", mode="before")
    @classmethod
    def strip_and_lower_email_before(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("email", mode="after")
    @classmethod
    def lower_email_after(cls, value: EmailStr) -> str:
        return str(value).lower()

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Password must have at least 8 characters")
        if not any(c.isupper() for c in value):
            raise ValueError("Password must have at least one uppercase letter")
        if not any(c.islower() for c in value):
            raise ValueError("Password must have at least one lowercase letter")
        if not any(c.isdigit() for c in value):
            raise ValueError("Password must have at least one digit")
        return value


class LoginScheme(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(
        max_length=255,
        description="User email address",
        examples=["user@example.com"],
    )
    password: str = Field(
        ...,
        max_length=128,
        description="Plaintext user password",
        examples=["StrongP@ssw0rd!"],
    )

    @field_validator("email", mode="before")
    @classmethod
    def strip_and_lower_email_before(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("email", mode="after")
    @classmethod
    def lower_email_after(cls, value: EmailStr) -> str:
        return str(value).lower()


class TokenInfo(BaseModel):
    access_token: str = Field(
        ..., description="JWT Access Token for API authorization"
    )
    token_type: str = Field(default="Bearer", description="Token type")


class MessageResponse(BaseModel):
    message: str
