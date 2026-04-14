"""
Async SQLAlchemy session factory.
Uses asyncpg driver for PostgreSQL.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,   # Keep objects usable after commit
    autoflush=True,
    autocommit=False,
)


async def init_db() -> None:
    """Create all tables on startup (idempotent). Use Alembic for migrations in production."""
    from app.models.models import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
