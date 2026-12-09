import os
from collections.abc import AsyncGenerator
from pathlib import Path

import httpx
import pytest
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Configure isolated test environment before importing app/config
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["JWT__ALGORITHM"] = "ES256"
os.environ["JWT__ACCESS_TOKEN_EXPIRE_MINS"] = "15"
os.environ["ADMIN__EMAIL"] = "Admin@Example.com"
os.environ["ADMIN__PASSWORD"] = "AdminPass123!"

from src.core.base import Base, get_session  # noqa: E402
from src.core.config import get_settings  # noqa: E402
from src.main import create_app  # noqa: E402
from src.product_tariffs.model import ProductTariff  # noqa: E402, F401
from src.products.model import Product  # noqa: E402, F401
from src.tariffs.model import Tariff  # noqa: E402, F401
from src.templates.model import PriceTagTemplate  # noqa: E402, F401
from src.users.model import User  # noqa: E402, F401


@pytest.fixture(autouse=True)
def reset_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
async def test_engine(tmp_path: Path) -> AsyncGenerator[AsyncEngine, None]:
    db_file = tmp_path / "test_auth.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture
def test_session_factory(
    test_engine: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(bind=test_engine, expire_on_commit=False)


@pytest.fixture
async def db_session(
    test_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        yield session


@pytest.fixture
async def test_app(test_session_factory: async_sessionmaker[AsyncSession]):
    application = create_app(session_factory=test_session_factory)

    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        async with test_session_factory() as session:
            yield session

    application.dependency_overrides[get_session] = override_get_session

    async with application.router.lifespan_context(application):
        yield application

    application.dependency_overrides.clear()


@pytest.fixture
async def client(test_app) -> AsyncGenerator[httpx.AsyncClient, None]:
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as async_client:
        yield async_client
