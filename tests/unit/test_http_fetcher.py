import httpx
import pytest
import respx

from app.services.http_fetcher import HttpFetcher, URLFetchError


@pytest.fixture
def fetcher():
    return HttpFetcher(timeout=5, max_body_size=1000)


@pytest.mark.asyncio
async def test_fetch_success(fetcher):
    with respx.mock:
        respx.get("https://example.com").mock(
            return_value=httpx.Response(
                200,
                text="<html>Hello</html>",
                headers={"content-type": "text/html", "server": "nginx"},
            )
        )
        result = await fetcher.fetch("https://example.com")

    assert result.status_code == 200
    assert result.headers["content-type"] == "text/html"
    assert "<html>" in result.page_source


@pytest.mark.asyncio
async def test_fetch_timeout(fetcher):
    with respx.mock:
        respx.get("https://slow.example.com").mock(
            side_effect=httpx.TimeoutException("timed out")
        )
        with pytest.raises(URLFetchError, match="Timeout"):
            await fetcher.fetch("https://slow.example.com")


@pytest.mark.asyncio
async def test_fetch_connection_error(fetcher):
    with respx.mock:
        respx.get("https://down.example.com").mock(
            side_effect=httpx.ConnectError("connection refused")
        )
        with pytest.raises(URLFetchError, match="Connection failed"):
            await fetcher.fetch("https://down.example.com")


@pytest.mark.asyncio
async def test_fetch_request_error(fetcher):
    with respx.mock:
        respx.get("https://bad.example.com").mock(
            side_effect=httpx.RequestError("generic error")
        )
        with pytest.raises(URLFetchError, match="Request error"):
            await fetcher.fetch("https://bad.example.com")


@pytest.mark.asyncio
async def test_fetch_truncates_large_body(fetcher):
    large_body = "x" * 2000
    with respx.mock:
        respx.get("https://example.com").mock(
            return_value=httpx.Response(200, text=large_body)
        )
        result = await fetcher.fetch("https://example.com")

    assert len(result.page_source) == 1000


@pytest.mark.asyncio
async def test_fetch_non_200_still_returns(fetcher):
    with respx.mock:
        respx.get("https://example.com/404").mock(
            return_value=httpx.Response(404, text="Not Found")
        )
        result = await fetcher.fetch("https://example.com/404")

    assert result.status_code == 404
    assert result.page_source == "Not Found"
