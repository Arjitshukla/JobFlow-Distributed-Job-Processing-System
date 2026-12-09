from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings

# Create an asynchronous PostgreSQL engine.
engine = create_async_engine(
    settings.database_url,
    echo=True,
)

# Create reusable asynchronous database sessions.
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session for each API request."""
    async with AsyncSessionLocal() as session:
        yield session
