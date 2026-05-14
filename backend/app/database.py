"""
Asynchronous database connection pool using asyncpg.
Provides lifecycle management (startup/shutdown) and a dependency
for acquiring individual connections within request handlers.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import asyncpg

from app.config import get_settings

logger = logging.getLogger(__name__)

# Module-level pool reference managed by lifespan events
_pool: asyncpg.Pool | None = None


async def create_pool() -> asyncpg.Pool:
    """Creates and returns a new asyncpg connection pool."""
    settings = get_settings()
    pool = await asyncpg.create_pool(
        dsn=settings.database_url,
        min_size=2,
        max_size=10,
        command_timeout=30,
    )
    logger.info("Database connection pool created successfully.")
    return pool


async def close_pool() -> None:
    """Gracefully closes the database connection pool."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
        logger.info("Database connection pool closed.")


def get_pool() -> asyncpg.Pool:
    """Returns the active connection pool. Raises if not initialized."""
    if _pool is None:
        raise RuntimeError(
            "Database pool is not initialized. "
            "Ensure the application lifespan has started."
        )
    return _pool


async def set_pool(pool: asyncpg.Pool) -> None:
    """Sets the module-level pool reference. Called during app startup."""
    global _pool
    _pool = pool


@asynccontextmanager
async def get_connection() -> AsyncGenerator[asyncpg.Connection, None]:
    """
    Async context manager that acquires a connection from the pool
    and releases it back when done. Use within service functions.
    """
    pool = get_pool()
    connection = await pool.acquire()
    try:
        yield connection
    finally:
        await pool.release(connection)
