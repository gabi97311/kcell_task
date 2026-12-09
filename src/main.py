from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.auth.router import router as auth_router
from src.auth.seed import seed_admin
from src.core.base import get_session_maker
from src.core.config import get_settings
from src.core.exc_handlers import register_exception_handlers
from src.users.router import router as users_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    session_factory: async_sessionmaker[AsyncSession] = (
        getattr(app.state, "session_factory", None) or get_session_maker()
    )
    async with session_factory() as session:
        await seed_admin(session)
    yield


def create_app(
    session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> FastAPI:
    settings = get_settings()
    application = FastAPI(title=settings.app_name, lifespan=lifespan)

    if session_factory is not None:
        application.state.session_factory = session_factory

    register_exception_handlers(application)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(auth_router)
    application.include_router(users_router)

    return application


app = create_app()
