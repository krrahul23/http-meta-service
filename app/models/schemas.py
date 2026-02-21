from datetime import datetime

from pydantic import BaseModel, HttpUrl, field_validator

from app.models.domain import CookieInfo, MetadataStatus


class MetadataRequest(BaseModel):
    url: HttpUrl

    @field_validator("url")
    @classmethod
    def validate_scheme(cls, v: HttpUrl) -> HttpUrl:
        if v.scheme not in ("http", "https"):
            raise ValueError("URL scheme must be http or https")
        return v


class MetadataResponse(BaseModel):
    id: str
    url: str
    status: MetadataStatus
    headers: dict[str, str]
    cookies: list[CookieInfo]
    page_source: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_doc(cls, doc: dict) -> "MetadataResponse":
        return cls(
            id=str(doc["_id"]),
            url=doc["url"],
            status=doc["status"],
            headers=doc.get("headers", {}),
            cookies=doc.get("cookies", []),
            page_source=doc.get("page_source", ""),
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
        )


class MetadataAcceptedResponse(BaseModel):
    id: str
    url: str
    status: MetadataStatus
    message: str


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
