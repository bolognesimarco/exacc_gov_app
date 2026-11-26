from fastapi import APIRouter, Depends, Query

from app.api.deps import get_ready_store
from app.data.store import ExcelSnapshotStore
from app.schemas.reconciliation import ReconciliationResponse
from app.services.queries import query_reconciliation

router = APIRouter(prefix="/reconciliation", tags=["reconciliation"])


@router.get("", response_model=ReconciliationResponse)
def get_reconciliation(
    status: str | None = Query(default=None),
    ambiente: str | None = Query(default=None),
    itp_ap_coe: str | None = Query(default=None),
    tribe_unit_coe: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    store: ExcelSnapshotStore = Depends(get_ready_store),
) -> ReconciliationResponse:
    return query_reconciliation(
        store,
        status=status,
        ambiente=ambiente,
        itp_ap_coe=itp_ap_coe,
        tribe_unit_coe=tribe_unit_coe,
        search=search,
        limit=limit,
        offset=offset,
    )
