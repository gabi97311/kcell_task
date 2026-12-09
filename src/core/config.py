# src/core/config.py
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class AuthJWT(BaseModel):
    private_key_path: Path = BASE_DIR / "certs" / "private_key.pem"
    public_key_path: Path = BASE_DIR / "certs" / "public_key.pem"
    algorithm: str = "ES256"
    access_token_expire_mins: int = Field(default=60, gt=0)
    refresh_token_expire_days: int = Field(default=30, gt=0)


class AdminSeed(BaseModel):
    email: str
    password: SecretStr


class RenderSettings(BaseModel):
    fonts_dir: Path = BASE_DIR / "src" / "fonts"
    templates_seed_dir: Path = BASE_DIR / "templates_seed"
    public_frontend_url: str = "http://127.0.0.1:3000"
    max_tags_per_request: int = Field(default=5000, gt=0)  # защита от огромных PDF
    max_copies_per_item: int = Field(default=500, gt=0)


class Settings(BaseSettings):
    app_name: str = "price-tags"
    environment: Literal["local", "test", "prod"] = "local"
    debug: bool = False

    database_url: str  # postgresql+asyncpg://user:pass@host:5432/db
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    jwt: AuthJWT = AuthJWT()
    admin: AdminSeed
    render: RenderSettings = RenderSettings()

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    @computed_field
    @property
    def is_prod(self) -> bool:
        return self.environment == "prod"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
