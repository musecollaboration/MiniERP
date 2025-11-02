from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import MetaData

from accounting.core.config import get_settings


_naming_convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=_naming_convention)


def _create_engine() -> AsyncEngine:
    settings = get_settings()
    echo = settings.environment == "development"
    return create_async_engine(
        settings.database_url,
        echo=echo,
        pool_pre_ping=True,
    )


def _create_session_factory(db_engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(db_engine, expire_on_commit=False)


engine: AsyncEngine = _create_engine()
AsyncSessionFactory: async_sessionmaker[AsyncSession] = _create_session_factory(engine)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session for request lifecycle."""

    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_engine() -> None:
    """Initialize connection pool (no-op placeholder for future hooks)."""

    # Trigger connection to verify credentials.
    async with engine.begin() as conn:
        await conn.run_sync(lambda _: None)


async def dispose_engine() -> None:
    """Dispose engine on shutdown."""

    await engine.dispose()
