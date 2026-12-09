import asyncio

from argon2 import PasswordHasher as Argon2Hasher
from argon2.exceptions import (
    HashingError,
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)

from src.core.exceptions import HasherError

# Precomputed valid Argon2id hash with matching parameters (t=3, m=65536, p=4)
# used to equalize timing when login is attempted for a non-existent email.
DUMMY_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$+9A94kqyIRndfpC6PSmuyg"
    "$Me3Idl2IvK/08xD6yulQqLKf9nJE+3YlZ/zn75nqUS4"
)


class PasswordHasher:
    def __init__(
        self,
        time_cost: int = 3,
        memory_cost: int = 65536,
        parallelism: int = 4,
    ):
        self._hasher = Argon2Hasher(
            time_cost=time_cost,
            memory_cost=memory_cost,
            parallelism=parallelism,
        )

    async def hash(self, password: str) -> str:
        try:
            return await asyncio.to_thread(self._hasher.hash, password)
        except HashingError as e:
            raise HasherError("Failed to hash password") from e

    async def verify(self, hashed_password: str, plain_password: str) -> bool:
        try:
            await asyncio.to_thread(
                self._hasher.verify, hashed_password, plain_password
            )
            return True
        except (VerifyMismatchError, InvalidHashError, VerificationError):
            return False

    async def needs_rehash(self, hashed_password: str) -> bool:
        return self._hasher.check_needs_rehash(hashed_password)


hasher = PasswordHasher()
