from sqlalchemy import MetaData, func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from typing import Annotated
from fastapi import Depends
from datetime import datetime


from src.core.config import settings

async_engine = create_async_engine(settings.AUTH_DATABASE_URL)

AsyncSessionLocal = async_sessionmaker(
    bind = async_engine,
    expire_on_commit= False
)
async def get_session():
    async with AsyncSessionLocal() as session:
        yield session
        
AsyncSessionDep = Annotated[AsyncSession, Depends(get_session)]

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

class Base(DeclarativeBase):
    pass
