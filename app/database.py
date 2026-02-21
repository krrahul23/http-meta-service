import asyncio
import logging

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings

logger = logging.getLogger(__name__)

_client: AsyncIOMotorClient | None = None
_database: AsyncIOMotorDatabase | None = None


async def connect_db() -> None:
    """Connect to MongoDB with retry logic for resilience."""
    global _client, _database
    max_retries = 15
    retry_delay = 2

    for attempt in range(1, max_retries + 1):
        try:
            _client = AsyncIOMotorClient(settings.mongodb_url)
            await _client.admin.command("ping")
            _database = _client[settings.mongodb_db_name]
            logger.info("Connected to MongoDB at %s", settings.mongodb_url)
            return
        except Exception as exc:
            logger.warning(
                "MongoDB connection attempt %d/%d failed: %s",
                attempt,
                max_retries,
                exc,
            )
            if attempt == max_retries:
                raise RuntimeError(
                    f"Could not connect to MongoDB after {max_retries} attempts"
                ) from exc
            await asyncio.sleep(retry_delay)


async def close_db() -> None:
    """Close the MongoDB connection."""
    global _client, _database
    if _client:
        _client.close()
        _client = None
        _database = None
        logger.info("MongoDB connection closed")


async def get_database() -> AsyncIOMotorDatabase:
    """FastAPI dependency that returns the database instance."""
    if _database is None:
        raise RuntimeError("Database not initialized. Call connect_db() first.")
    return _database


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create required indexes on the url_metadata collection."""
    collection = db["url_metadata"]
    await collection.create_index("url_hash", unique=True)
    await collection.create_index("status")
    logger.info("MongoDB indexes ensured")
