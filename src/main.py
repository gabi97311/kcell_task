from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.auth.router import router as auth_router
from src.auth.seed import seed_admin
from src.core.base import get_session_maker
from src.core.config import get_settings
from src.core.exc_handlers import register_exception_handlers
from src.price_tags.router import router as price_tags_router
from src.product_tariffs.router import (
    public_router as public_products_router,
    router as product_tariffs_router,
)
from src.products.router import router as products_router
from src.tariffs.router import router as tariffs_router
from src.templates.router import router as templates_router
from src.templates.seed import seed_templates
from src.users.router import router as users_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    session_factory: async_sessionmaker[AsyncSession] = (
        getattr(app.state, "session_factory", None) or get_session_maker()
    )
    async with session_factory() as session:
        await seed_admin(session)
        await seed_templates(session)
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
    application.include_router(tariffs_router)
    application.include_router(products_router)
    application.include_router(product_tariffs_router)
    application.include_router(public_products_router)
    application.include_router(templates_router)
    application.include_router(price_tags_router)

    @application.get("/health", tags=["Health"])
    async def health():
        return {"status": "ok"}

    return application


app = create_app()
