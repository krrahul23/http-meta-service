from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.database import get_database
from app.repositories.metadata_repo import MetadataRepository
from app.services.http_fetcher import HttpFetcher
from app.services.metadata_service import MetadataService


async def get_metadata_service(
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> MetadataService:
    collection = db["url_metadata"]
    repo = MetadataRepository(collection)
    fetcher = HttpFetcher(
        timeout=settings.fetch_timeout,
        max_body_size=settings.fetch_max_body_size,
    )
    return MetadataService(repo=repo, fetcher=fetcher)
