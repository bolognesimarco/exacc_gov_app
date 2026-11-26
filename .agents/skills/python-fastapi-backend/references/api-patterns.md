# FastAPI Backend Reference Patterns

## Recommended Directory Layout

```text
backend/
├── app/
│   ├── api/
│   │   ├── deps.py            # FastAPI Depends() providers (snapshot store, admin auth)
│   │   └── v1/
│   │       ├── router.py      # Aggregates v1 routers
│   │       ├── health.py      # /health/live, /health/ready, /api/v1/metadata
│   │       ├── admin.py       # /api/v1/admin/reload (or upload)
│   │       └── resources.py   # Domain query endpoints over the 2 Excel datasets
│   ├── core/
│   │   ├── config.py          # pydantic-settings Settings class
│   │   └── logging.py         # Structured JSON logging to stdout
│   ├── data/
│   │   ├── sources.py         # Local filesystem / object storage Excel source abstraction
│   │   ├── loader.py          # Excel parsing, normalization, schema validation
│   │   └── store.py           # Atomic snapshot manager + DuckDB/SQLite query engine
│   ├── schemas/
│   │   └── common.py          # PaginatedResponse[T], DatasetMetadata, ErrorResponse
│   ├── services/
│   └── main.py                # FastAPI factory + lifespan + CORS
├── tests/
│   ├── fixtures/              # Small synthetic .xlsx test files (valid + malformed)
│   ├── test_health.py
│   ├── test_loader.py
│   └── test_api.py
├── Dockerfile
└── pyproject.toml
```

## Lifespan & Dependency Pattern

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.config import get_settings
from app.data.store import ExcelSnapshotStore

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    store = ExcelSnapshotStore(settings)
    store.reload(strict=False)  # Process starts; /health/ready reports 503 if load fails
    app.state.store = store
    yield
    store.close()
```

## Standard Paginated Envelope

```python
from typing import Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int
    dataset_version: str
```

## Testing Guidelines

- Never depend on real production Excel files in unit tests. Generate small
  in-memory or temp `.xlsx` fixtures with `openpyxl` inside `pytest` fixtures.
- Test at least:
  1. Happy-path queries and cross-Excel joins.
  2. Pagination bounds and invalid sort/filter parameters (`422`).
  3. `/health/ready` returning `503` when data is not loaded and `200` once loaded.
  4. Hot-reload rollback when a malformed Excel file is supplied (old snapshot remains active).
