from datetime import datetime, timedelta, timezone
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Any

import jwt

from src.core.config import get_settings
from src.users.model import User


class TokenType(StrEnum):
    ACCESS = "access"


TOKEN_TYPE_CLAIM: str = "type"


@lru_cache(maxsize=8)
def _read_key(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def encode_jwt(
    payload: dict[str, Any],
    private_key: str | None = None,
    algorithm: str | None = None,
    expire_minutes: int | None = None,
    expire_timedelta: timedelta | None = None,
) -> str:
    jwt_settings = get_settings().jwt
    key = (
        private_key
        if private_key is not None
        else _read_key(jwt_settings.private_key_path)
    )
    alg = algorithm if algorithm is not None else jwt_settings.algorithm
    exp_min = (
        expire_minutes
        if expire_minutes is not None
        else jwt_settings.access_token_expire_mins
    )

    to_encode = payload.copy()
    now = datetime.now(timezone.utc)
    if expire_timedelta is not None:
        expire = now + expire_timedelta
    else:
        expire = now + timedelta(minutes=exp_min)

    to_encode.update({"exp": expire, "iat": now})
    return jwt.encode(to_encode, key, algorithm=alg)


def decode_jwt(
    token: str,
    public_key: str | None = None,
    algorithm: str | None = None,
) -> dict[str, Any]:
    jwt_settings = get_settings().jwt
    key = (
        public_key
        if public_key is not None
        else _read_key(jwt_settings.public_key_path)
    )
    alg = algorithm if algorithm is not None else jwt_settings.algorithm

    return jwt.decode(
        token,
        key,
        algorithms=[alg],
        options={"require": ["exp", "iat", "sub"]},
    )


def create_access_token(user: User) -> str:
    payload: dict[str, Any] = {
        "sub": str(user.id),
        TOKEN_TYPE_CLAIM: TokenType.ACCESS.value,
    }
    return encode_jwt(payload)
