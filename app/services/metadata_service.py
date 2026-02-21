import hashlib
import logging
from datetime import datetime, timezone
from urllib.parse import urlparse

from app.models.domain import MetadataStatus
from app.repositories.metadata_repo import MetadataRepository
from app.services.http_fetcher import HttpFetcher

logger = logging.getLogger(__name__)


class MetadataService:
    def __init__(self, repo: MetadataRepository, fetcher: HttpFetcher) -> None:
        self._repo = repo
        self._fetcher = fetcher

    @staticmethod
    def normalize_url(url: str) -> str:
        parsed = urlparse(url)
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        path = parsed.path.rstrip("/") or "/"
        return f"{scheme}://{netloc}{path}"

    @staticmethod
    def hash_url(url: str) -> str:
        normalized = MetadataService.normalize_url(url)
        return hashlib.sha256(normalized.encode()).hexdigest()

    async def collect_metadata(self, url: str) -> dict:
        """Synchronously fetch URL metadata and store it (used by POST)."""
        url_str = str(url)
        url_hash = self.hash_url(url_str)
        now = datetime.now(timezone.utc)

        result = await self._fetcher.fetch(url_str)

        document = {
            "url": url_str,
            "url_hash": url_hash,
            "status": MetadataStatus.COMPLETED,
            "headers": result.headers,
            "cookies": [c.model_dump() for c in result.cookies],
            "page_source": result.page_source,
            "error": None,
            "created_at": now,
            "updated_at": now,
        }

        doc_id = await self._repo.upsert_by_url_hash(url_hash, document)
        document["_id"] = doc_id
        return document

    async def get_or_trigger_collection(self, url: str) -> tuple[dict, bool]:
        """
        Look up metadata by URL.
        Returns (document, is_new) where is_new=True means a background task is needed.
        """
        url_str = str(url)
        url_hash = self.hash_url(url_str)

        doc = await self._repo.find_by_url_hash(url_hash)
        if doc is not None:
            return doc, False

        now = datetime.now(timezone.utc)
        pending_doc = {
            "url": url_str,
            "url_hash": url_hash,
            "status": MetadataStatus.PENDING,
            "headers": {},
            "cookies": [],
            "page_source": "",
            "error": None,
            "created_at": now,
            "updated_at": now,
        }
        doc_id = await self._repo.insert(pending_doc)
        pending_doc["_id"] = doc_id
        return pending_doc, True

    async def collect_and_update(self, doc_id: str, url: str) -> None:
        """Background task: fetch URL metadata and update the DB record."""
        try:
            result = await self._fetcher.fetch(url)
            await self._repo.update(doc_id, {
                "status": MetadataStatus.COMPLETED,
                "headers": result.headers,
                "cookies": [c.model_dump() for c in result.cookies],
                "page_source": result.page_source,
                "error": None,
                "updated_at": datetime.now(timezone.utc),
            })
            logger.info("Background collection completed for %s", url)
        except Exception as exc:
            logger.error("Background collection failed for %s: %s", url, exc)
            await self._repo.update(doc_id, {
                "status": MetadataStatus.FAILED,
                "error": str(exc),
                "updated_at": datetime.now(timezone.utc),
            })

    async def get_by_id(self, doc_id: str) -> dict | None:
        return await self._repo.find_by_id(doc_id)
