from fastapi import APIRouter, Depends

from app.api.deps import get_ready_store
from app.data.store import ExcelSnapshotStore
from app.schemas.dashboard import DashboardKPIs
from app.services.queries import query_dashboard_kpis

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/kpis", response_model=DashboardKPIs)
def get_dashboard_kpis(store: ExcelSnapshotStore = Depends(get_ready_store)) -> DashboardKPIs:
    return query_dashboard_kpis(store)
