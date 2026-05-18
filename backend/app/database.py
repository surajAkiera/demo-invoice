"""
Aarama E-Invoicing Platform — Database Engine
Async SQLAlchemy 2.0 with PostgreSQL (production) or SQLite (tests)
"""
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()

# Pool tuning args (pool_size, max_overflow) are PostgreSQL-specific.
# SQLite uses a single connection by default and rejects these args.
# We auto-detect the driver so the same engine code works in both prod and tests.
_engine_kwargs: dict = {"echo": settings.DATABASE_ECHO}
if "sqlite" not in settings.DATABASE_URL:
    _engine_kwargs.update(pool_size=20, max_overflow=10, pool_pre_ping=True)

engine = create_async_engine(settings.DATABASE_URL, **_engine_kwargs)

async_session = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    """FastAPI dependency: yields an async DB session."""
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
