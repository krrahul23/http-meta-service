from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from app.dependencies import get_metadata_service
from app.models.domain import MetadataStatus
from app.models.schemas import (
    MetadataAcceptedResponse,
    MetadataRequest,
    MetadataResponse,
)
from app.services.http_fetcher import URLFetchError
from app.services.metadata_service import MetadataService
from app.worker.background import run_collection_task

router = APIRouter(tags=["metadata"])


@router.post(
    "/metadata",
    response_model=MetadataResponse,
    status_code=201,
    summary="Create metadata record for a URL",
)
async def create_metadata(
    request: MetadataRequest,
    service: MetadataService = Depends(get_metadata_service),
) -> MetadataResponse:
    try:
        doc = await service.collect_metadata(str(request.url))
    except URLFetchError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    return MetadataResponse.from_doc(doc)


@router.get(
    "/metadata",
    summary="Retrieve metadata for a URL",
    responses={
        200: {"model": MetadataResponse},
        202: {"model": MetadataAcceptedResponse},
    },
)
async def get_metadata(
    url: str = Query(..., description="The URL to look up"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    service: MetadataService = Depends(get_metadata_service),
) -> JSONResponse:
    doc, is_new = await service.get_or_trigger_collection(url)

    if is_new:
        background_tasks.add_task(
            run_collection_task,
            service=service,
            doc_id=str(doc["_id"]),
            url=url,
        )
        accepted = MetadataAcceptedResponse(
            id=str(doc["_id"]),
            url=doc["url"],
            status=MetadataStatus.PENDING,
            message="Metadata collection has been initiated. Retry this request shortly.",
        )
        return JSONResponse(status_code=202, content=accepted.model_dump())

    if doc["status"] == MetadataStatus.PENDING:
        accepted = MetadataAcceptedResponse(
            id=str(doc["_id"]),
            url=doc["url"],
            status=MetadataStatus.PENDING,
            message="Metadata collection is in progress. Retry this request shortly.",
        )
        return JSONResponse(status_code=202, content=accepted.model_dump())

    response = MetadataResponse.from_doc(doc)
    return JSONResponse(status_code=200, content=response.model_dump(mode="json"))


@router.get(
    "/metadata/{metadata_id}",
    response_model=MetadataResponse,
    summary="Retrieve metadata by ID",
    responses={404: {"description": "Record not found"}},
)
async def get_metadata_by_id(
    metadata_id: str,
    service: MetadataService = Depends(get_metadata_service),
) -> MetadataResponse:
    doc = await service.get_by_id(metadata_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Metadata record not found")
    return MetadataResponse.from_doc(doc)
