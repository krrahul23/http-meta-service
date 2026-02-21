# HTTP Metadata Inventory Service

A FastAPI service that collects and serves HTTP metadata (headers, cookies, page source) for URLs, backed by MongoDB.

## Architecture

```
Client → FastAPI Router → MetadataService → MetadataRepository → MongoDB
                                          → HttpFetcher → External URLs
```

- **Router layer** — HTTP transport, request validation, status codes
- **Service layer** — Business logic, URL normalization, cache-hit/miss orchestration
- **Repository layer** — MongoDB CRUD via async motor driver
- **Background worker** — Async metadata collection on cache misses (non-blocking)

## Prerequisites

- Docker & Docker Compose

## Quick Start

```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`.

## API Documentation

Interactive Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)

### Endpoints

#### POST /api/v1/metadata

Create a metadata record by fetching a URL synchronously.

```bash
curl -X POST http://localhost:8000/api/v1/metadata \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

**Response:** `201 Created` with full metadata (headers, cookies, page source).

#### GET /api/v1/metadata?url=...

Retrieve metadata for a URL. If not cached, triggers background collection.

```bash
# First request (cache miss) — returns 202
curl "http://localhost:8000/api/v1/metadata?url=https://example.com"

# Subsequent request (cache hit) — returns 200
curl "http://localhost:8000/api/v1/metadata?url=https://example.com"
```

**Responses:**
- `200 OK` — Metadata found and returned
- `202 Accepted` — Collection initiated, retry shortly

#### GET /api/v1/metadata/{id}

Retrieve metadata by document ID.

```bash
curl http://localhost:8000/api/v1/metadata/65a1b2c3d4e5f6a7b8c9d0e1
```

**Responses:**
- `200 OK` — Record found
- `404 Not Found` — No record with that ID

#### GET /health

Health check endpoint.

```bash
curl http://localhost:8000/health
```

## Running Tests

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=app --cov-report=term-missing
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MONGODB_URL` | `mongodb://localhost:27017` | MongoDB connection string |
| `MONGODB_DB_NAME` | `metadata_inventory` | Database name |
| `FETCH_TIMEOUT` | `10` | HTTP fetch timeout in seconds |
| `LOG_LEVEL` | `info` | Logging level |

## Design Decisions

- **URL deduplication:** URLs are normalized (lowercased scheme/host, stripped trailing slash) and SHA-256 hashed. The hash is used as a unique MongoDB index for fast O(1) lookups.
- **Background collection:** Uses FastAPI's `BackgroundTasks` to run metadata fetching after the response is sent — no external message queue, no self-HTTP calls, no polling.
- **Async all the way:** motor (async MongoDB driver) + httpx (async HTTP client) ensure non-blocking I/O throughout.
- **Resilience:** MongoDB healthcheck in Docker Compose + retry logic on app startup ensures graceful handling of startup delays.
