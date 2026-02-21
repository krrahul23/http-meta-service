import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.database import close_db, connect_db, ensure_indexes, get_database
from app.models.schemas import HealthResponse
from app.routers.metadata import router as metadata_router

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — connecting to MongoDB...")
    await connect_db()
    db = await get_database()
    await ensure_indexes(db)
    logger.info("Application startup complete")
    yield
    logger.info("Shutting down — closing MongoDB connection...")
    await close_db()


app = FastAPI(
    title="HTTP Metadata Inventory Service",
    description="Collects and serves HTTP metadata (headers, cookies, page source) for URLs.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(metadata_router, prefix="/api/v1")


@app.get("/", tags=["health"])
async def root():
    return {"status": "ok", "service": "HTTP Metadata Inventory Service"}


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health():
    try:
        db = await get_database()
        await db.client.admin.command("ping")
        return HealthResponse(status="healthy", database_connected=True)
    except Exception:
        return HealthResponse(status="unhealthy", database_connected=False)
