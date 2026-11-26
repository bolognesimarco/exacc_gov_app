---
name: python-fastapi-backend
description: >-
  Build, structure, test, and maintain the Python + FastAPI cloud backend
  component in `backend/`. Use this skill when creating REST endpoints,
  Pydantic schemas, configuration settings, health/readiness probes, CORS
  middleware, reload/upload endpoints, or pytest suites.
---

# Python + FastAPI Backend Component Skill

Use this skill for all work inside the `backend/` cloud component.

## Target Stack & Architecture

- **Runtime & Tooling**: Python 3.12+, FastAPI, Uvicorn, Pydantic v2,
  `pydantic-settings`, `pytest`, `httpx`, `ruff`, `mypy`. Prefer `pyproject.toml`
  (compatible with `uv` or `pip`).
- **Layered Structure**:
  - `app/api/v1/` — thin HTTP routers (request parsing, status codes, dependency injection).
  - `app/schemas/` — Pydantic v2 request/response DTOs (explicit response models on every route).
  - `app/services/` — business logic and cross-workbook query orchestration.
  - `app/data/` — Excel snapshot loader & query repository (follow the `excel-as-database` skill).
  - `app/core/` — typed settings (`BaseSettings`), structured JSON logging, security/auth helpers.

See [references/api-patterns.md](./references/api-patterns.md) for the folder
layout, lifespan startup pattern, standard pagination envelope, and health probes.

## Mandatory Conventions

1. **Lifespan Initialization**: Load the initial 2-Excel snapshot inside FastAPI's
   `lifespan` context manager and attach the snapshot manager to `app.state`.
   Never parse `.xlsx` files inside request handlers.
2. **Readiness vs Liveness**:
   - `GET /health/live` — returns `200 OK` whenever the process is alive.
   - `GET /health/ready` — returns `200 OK` with dataset version/timestamps only
     when both Excel workbooks are loaded and valid; returns `503 Service Unavailable`
     otherwise.
3. **Sync vs Async Blocking Rules**:
   - Use `def` (threadpool-executed by FastAPI) or `anyio.to_thread.run_sync(...)`
     for CPU/IO-bound DuckDB/SQLite/Excel parsing operations so the asyncio event
     loop is never blocked.
4. **Pagination, Filtering & Sorting**:
   - Every collection endpoint must enforce bounded pagination (`limit` default 50,
     max 500; `offset >= 0`) and return `{ items, total, limit, offset, dataset_version }`.
   - Whitelist sortable columns explicitly to prevent SQL injection when using
     DuckDB/SQLite queries.
5. **Protected Reload / Upload**:
   - Expose reload/upload endpoints under `/api/v1/admin/` protected at minimum by
     a configurable API token/header (`ADMIN_API_KEY`) or cloud auth layer.
   - Always validate the uploaded files before swapping the active snapshot.
6. **CORS**: Read `CORS_ALLOW_ORIGINS` strictly from environment variables (comma-
   separated list). Never leave `["*"]` with `allow_credentials=True`.

## Verification Steps

Run from `backend/` before completing backend changes:

```bash
cd backend && ruff check . && mypy app && pytest -q
```

When adding or changing endpoints/schemas, verify the OpenAPI schema generates
cleanly without runtime errors (e.g., via a test calling `GET /openapi.json`).
