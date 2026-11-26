from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_ready_store
from app.data.store import ExcelSnapshotStore
from app.schemas.common import FilterOptionsResponse, PaginatedResponse
from app.schemas.governance import GovernanceRecord
from app.services.queries import (
    SORTABLE_GOV_COLUMNS,
    query_filter_options,
    query_governance_by_id,
    query_governance_records,
)

router = APIRouter(prefix="/governance", tags=["governance"])


@router.get("", response_model=PaginatedResponse[GovernanceRecord])
def list_governance_records(
    search: str | None = Query(default=None),
    ambiente: str | None = Query(default=None),
    itp_ap_coe: str | None = Query(default=None),
    itp_ap_coe_team: str | None = Query(default=None),
    tribe_unit_coe: str | None = Query(default=None),
    month: str | None = Query(default=None),
    status_activity: str | None = Query(default=None),
    status_dismissione: str | None = Query(default=None),
    scope_category: str | None = Query(default=None),
    instance_role: str | None = Query(default=None),
    shared_only: bool = Query(default=False),
    sort_by: str = Query(default="record_id"),
    sort_dir: Literal["asc", "desc"] = Query(default="asc"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    store: ExcelSnapshotStore = Depends(get_ready_store),
) -> PaginatedResponse[GovernanceRecord]:
    if sort_by not in SORTABLE_GOV_COLUMNS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid sort_by '{sort_by}'. Allowed: {', '.join(sorted(SORTABLE_GOV_COLUMNS))}",
        )
    return query_governance_records(
        store,
        search=search,
        ambiente=ambiente,
        itp_ap_coe=itp_ap_coe,
        itp_ap_coe_team=itp_ap_coe_team,
        tribe_unit_coe=tribe_unit_coe,
        month=month,
        status_activity=status_activity,
        status_dismissione=status_dismissione,
        scope_category=scope_category,
        instance_role=instance_role,
        shared_only=shared_only,
        sort_by=sort_by,
        sort_dir=sort_dir,
        limit=limit,
        offset=offset,
    )


@router.get("/filters", response_model=FilterOptionsResponse)
def get_governance_filter_options(
    store: ExcelSnapshotStore = Depends(get_ready_store),
) -> FilterOptionsResponse:
    return query_filter_options(store)


@router.get("/{record_id}", response_model=GovernanceRecord)
def get_governance_record(
    record_id: str,
    store: ExcelSnapshotStore = Depends(get_ready_store),
) -> GovernanceRecord:
    rec = query_governance_by_id(store, record_id)
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Governance record '{record_id}' not found",
        )
    return rec
