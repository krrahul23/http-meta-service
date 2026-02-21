import logging

import httpx

from app.models.domain import CookieInfo, FetchResult

logger = logging.getLogger(__name__)


class URLFetchError(Exception):
    """Raised when fetching a URL fails."""


class HttpFetcher:
    def __init__(self, timeout: int = 10, max_body_size: int = 5_000_000) -> None:
        self._timeout = timeout
        self._max_body_size = max_body_size

    async def fetch(self, url: str) -> FetchResult:
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                follow_redirects=True,
            ) as client:
                response = await client.get(url)
        except httpx.TimeoutException as exc:
            raise URLFetchError(f"Timeout fetching {url}") from exc
        except httpx.ConnectError as exc:
            raise URLFetchError(f"Connection failed for {url}") from exc
        except httpx.RequestError as exc:
            raise URLFetchError(f"Request error for {url}: {exc}") from exc

        headers = dict(response.headers)

        cookies: list[CookieInfo] = []
        for cookie in response.cookies.jar:
            cookies.append(
                CookieInfo(
                    name=cookie.name,
                    value=cookie.value,
                    domain=cookie.domain or "",
                    path=cookie.path or "/",
                    secure=cookie.secure,
                    httponly=bool(cookie.has_nonstandard_attr("httponly")),
                )
            )

        page_source = response.text
        if len(page_source) > self._max_body_size:
            page_source = page_source[: self._max_body_size]

        return FetchResult(
            headers=headers,
            cookies=cookies,
            page_source=page_source,
            status_code=response.status_code,
        )
