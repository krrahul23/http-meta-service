from unittest.mock import AsyncMock, patch

import pytest

from app.models.domain import FetchResult, MetadataStatus
from app.services.http_fetcher import URLFetchError
from app.services.metadata_service import MetadataService


@pytest.fixture
def mock_repo():
    repo = AsyncMock()
    repo.find_by_url_hash = AsyncMock(return_value=None)
    repo.find_by_id = AsyncMock(return_value=None)
    repo.insert = AsyncMock(return_value="abc123")
    repo.update = AsyncMock()
    repo.upsert_by_url_hash = AsyncMock(return_value="abc123")
    return repo


@pytest.fixture
def mock_fetcher():
    fetcher = AsyncMock()
    fetcher.fetch = AsyncMock(
        return_value=FetchResult(
            headers={"content-type": "text/html"},
            cookies=[],
            page_source="<html>Test</html>",
            status_code=200,
        )
    )
    return fetcher


@pytest.fixture
def service(mock_repo, mock_fetcher):
    return MetadataService(repo=mock_repo, fetcher=mock_fetcher)


def test_normalize_url():
    assert MetadataService.normalize_url("HTTPS://Example.COM/path/") == "https://example.com/path"
    assert MetadataService.normalize_url("http://test.com") == "http://test.com/"


def test_hash_url():
    h1 = MetadataService.hash_url("https://example.com")
    h2 = MetadataService.hash_url("https://example.com/")
    assert h1 == h2
    assert len(h1) == 64


@pytest.mark.asyncio
async def test_collect_metadata(service, mock_repo, mock_fetcher):
    doc = await service.collect_metadata("https://example.com")

    mock_fetcher.fetch.assert_called_once_with("https://example.com")
    mock_repo.upsert_by_url_hash.assert_called_once()
    assert doc["status"] == MetadataStatus.COMPLETED
    assert doc["page_source"] == "<html>Test</html>"


@pytest.mark.asyncio
async def test_get_or_trigger_collection_cache_hit(service, mock_repo):
    existing_doc = {
        "_id": "existing_id",
        "url": "https://example.com",
        "status": MetadataStatus.COMPLETED,
    }
    mock_repo.find_by_url_hash.return_value = existing_doc

    doc, is_new = await service.get_or_trigger_collection("https://example.com")

    assert is_new is False
    assert doc["_id"] == "existing_id"


@pytest.mark.asyncio
async def test_get_or_trigger_collection_cache_miss(service, mock_repo):
    mock_repo.find_by_url_hash.return_value = None

    doc, is_new = await service.get_or_trigger_collection("https://example.com")

    assert is_new is True
    assert doc["status"] == MetadataStatus.PENDING
    mock_repo.insert.assert_called_once()


@pytest.mark.asyncio
async def test_collect_and_update_success(service, mock_repo, mock_fetcher):
    await service.collect_and_update("doc123", "https://example.com")

    mock_fetcher.fetch.assert_called_once_with("https://example.com")
    mock_repo.update.assert_called_once()
    update_fields = mock_repo.update.call_args[0][1]
    assert update_fields["status"] == MetadataStatus.COMPLETED


@pytest.mark.asyncio
async def test_collect_and_update_failure(service, mock_repo, mock_fetcher):
    mock_fetcher.fetch.side_effect = URLFetchError("timeout")

    await service.collect_and_update("doc123", "https://example.com")

    mock_repo.update.assert_called_once()
    update_fields = mock_repo.update.call_args[0][1]
    assert update_fields["status"] == MetadataStatus.FAILED
    assert "timeout" in update_fields["error"]


@pytest.mark.asyncio
async def test_get_by_id(service, mock_repo):
    mock_repo.find_by_id.return_value = {"_id": "abc", "url": "https://example.com"}

    doc = await service.get_by_id("abc")

    assert doc is not None
    assert doc["url"] == "https://example.com"


@pytest.mark.asyncio
async def test_get_by_id_not_found(service, mock_repo):
    mock_repo.find_by_id.return_value = None

    doc = await service.get_by_id("nonexistent")

    assert doc is None
