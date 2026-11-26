from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_ready_store, get_store
from app.data.store import ExcelSnapshotStore
from app.schemas.common import DatasetMetadata, HealthResponse

health_router = APIRouter(tags=["health"])
metadata_router = APIRouter(tags=["metadata"])


@health_router.get("/health/live", response_model=HealthResponse)
def health_live() -> HealthResponse:
    return HealthResponse(status="ok")


@health_router.get("/health/ready", response_model=HealthResponse)
def health_ready(store: ExcelSnapshotStore = Depends(get_store)) -> HealthResponse:
    snap = store.current
    if snap is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=store.last_error or "Excel snapshot not ready",
        )
    return HealthResponse(
        status="ready",
        dataset_version=snap.version,
        loaded_at=snap.loaded_at,
        governance_rows=snap.governance_rows,
        inventory_rows=snap.inventory_rows,
    )


@metadata_router.get("/metadata", response_model=DatasetMetadata)
def get_metadata(store: ExcelSnapshotStore = Depends(get_ready_store)) -> DatasetMetadata:
    snap = store.current
    assert snap is not None
    return DatasetMetadata(
        dataset_version=snap.version,
        loaded_at=snap.loaded_at,
        governance_rows=snap.governance_rows,
        inventory_rows=snap.inventory_rows,
        governance_file=snap.governance_file,
        inventory_file=snap.inventory_file,
        warnings=snap.warnings,
    )
