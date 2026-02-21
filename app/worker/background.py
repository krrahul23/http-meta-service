import logging

from app.services.metadata_service import MetadataService

logger = logging.getLogger(__name__)


async def run_collection_task(
    service: MetadataService, doc_id: str, url: str
) -> None:
    """Wrapper for background metadata collection with error isolation."""
    logger.info("Starting background collection for URL: %s (doc_id: %s)", url, doc_id)
    try:
        await service.collect_and_update(doc_id, url)
    except Exception:
        logger.exception("Unhandled error in background collection for %s", url)
