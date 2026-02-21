from enum import StrEnum

from pydantic import BaseModel


class MetadataStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class CookieInfo(BaseModel):
    name: str
    value: str
    domain: str = ""
    path: str = "/"
    secure: bool = False
    httponly: bool = False


class FetchResult(BaseModel):
    headers: dict[str, str]
    cookies: list[CookieInfo]
    page_source: str
    status_code: int
