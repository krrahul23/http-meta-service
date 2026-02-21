import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

from app.database import get_database
from app.main import app


@pytest.fixture
def mock_db():
    client = AsyncMongoMockClient()
    return client["test_metadata"]


@pytest_asyncio.fixture
async def app_client(mock_db):
    async def override_get_db():
        return mock_db

    app.dependency_overrides[get_database] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_url():
    return "https://example.com"


@pytest.fixture
def sample_html():
    return "<html><head><title>Example</title></head><body>Hello</body></html>"
