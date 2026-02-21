from datetime import datetime, timezone

import pytest
from mongomock_motor import AsyncMongoMockClient

from app.repositories.metadata_repo import MetadataRepository


@pytest.fixture
def collection():
    client = AsyncMongoMockClient()
    db = client["test_db"]
    return db["url_metadata"]


@pytest.fixture
def repo(collection):
    return MetadataRepository(collection)


@pytest.fixture
def sample_doc():
    return {
        "url": "https://example.com",
        "url_hash": "abc123hash",
        "status": "completed",
        "headers": {"content-type": "text/html"},
        "cookies": [],
        "page_source": "<html>Test</html>",
        "error": None,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }


@pytest.mark.asyncio
async def test_insert_and_find_by_id(repo, sample_doc):
    doc_id = await repo.insert(sample_doc)
    assert doc_id is not None

    found = await repo.find_by_id(doc_id)
    assert found is not None
    assert found["url"] == "https://example.com"


@pytest.mark.asyncio
async def test_find_by_url_hash(repo, sample_doc):
    await repo.insert(sample_doc)

    found = await repo.find_by_url_hash("abc123hash")
    assert found is not None
    assert found["url_hash"] == "abc123hash"


@pytest.mark.asyncio
async def test_find_by_url_hash_not_found(repo):
    found = await repo.find_by_url_hash("nonexistent")
    assert found is None


@pytest.mark.asyncio
async def test_find_by_id_invalid(repo):
    found = await repo.find_by_id("invalid_id")
    assert found is None


@pytest.mark.asyncio
async def test_update(repo, sample_doc):
    doc_id = await repo.insert(sample_doc)

    await repo.update(doc_id, {"status": "failed", "error": "timeout"})

    found = await repo.find_by_id(doc_id)
    assert found["status"] == "failed"
    assert found["error"] == "timeout"


@pytest.mark.asyncio
async def test_upsert_creates_new(repo, sample_doc):
    doc_id = await repo.upsert_by_url_hash("new_hash", {**sample_doc, "url_hash": "new_hash"})
    assert doc_id is not None

    found = await repo.find_by_url_hash("new_hash")
    assert found is not None


@pytest.mark.asyncio
async def test_upsert_updates_existing(repo, sample_doc):
    await repo.insert(sample_doc)

    await repo.upsert_by_url_hash(
        "abc123hash",
        {**sample_doc, "page_source": "<html>Updated</html>"},
    )

    found = await repo.find_by_url_hash("abc123hash")
    assert found["page_source"] == "<html>Updated</html>"
