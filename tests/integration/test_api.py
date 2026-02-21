import httpx
import pytest
import respx

from app.models.domain import MetadataStatus


@pytest.mark.asyncio
async def test_post_metadata_success(app_client, sample_url, sample_html):
    with respx.mock:
        respx.get(sample_url).mock(
            return_value=httpx.Response(
                200,
                text=sample_html,
                headers={"content-type": "text/html", "server": "test"},
            )
        )
        response = await app_client.post(
            "/api/v1/metadata",
            json={"url": sample_url},
        )

    assert response.status_code == 201
    data = response.json()
    assert data["url"].rstrip("/") == sample_url.rstrip("/")
    assert data["status"] == "completed"
    assert data["headers"]["content-type"] == "text/html"
    assert sample_html in data["page_source"]


@pytest.mark.asyncio
async def test_post_metadata_invalid_url(app_client):
    response = await app_client.post(
        "/api/v1/metadata",
        json={"url": "not-a-url"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_post_metadata_fetch_failure(app_client):
    with respx.mock:
        respx.get("https://unreachable.example.com").mock(
            side_effect=httpx.ConnectError("connection refused")
        )
        response = await app_client.post(
            "/api/v1/metadata",
            json={"url": "https://unreachable.example.com"},
        )

    assert response.status_code == 502


@pytest.mark.asyncio
async def test_get_metadata_cache_miss(app_client, sample_url):
    response = await app_client.get(
        "/api/v1/metadata",
        params={"url": sample_url},
    )

    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "pending"
    assert "initiated" in data["message"].lower()


@pytest.mark.asyncio
async def test_get_metadata_cache_hit(app_client, sample_url, sample_html):
    with respx.mock:
        respx.get(sample_url).mock(
            return_value=httpx.Response(200, text=sample_html)
        )
        await app_client.post(
            "/api/v1/metadata",
            json={"url": sample_url},
        )

    response = await app_client.get(
        "/api/v1/metadata",
        params={"url": sample_url},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["page_source"] == sample_html


@pytest.mark.asyncio
async def test_get_metadata_by_id_found(app_client, sample_url, sample_html):
    with respx.mock:
        respx.get(sample_url).mock(
            return_value=httpx.Response(200, text=sample_html)
        )
        post_response = await app_client.post(
            "/api/v1/metadata",
            json={"url": sample_url},
        )

    doc_id = post_response.json()["id"]

    response = await app_client.get(f"/api/v1/metadata/{doc_id}")
    assert response.status_code == 200
    assert response.json()["id"] == doc_id


@pytest.mark.asyncio
async def test_get_metadata_by_id_not_found(app_client):
    response = await app_client.get("/api/v1/metadata/507f1f77bcf86cd799439011")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_metadata_by_id_invalid_id(app_client):
    response = await app_client.get("/api/v1/metadata/invalid")
    assert response.status_code == 404
