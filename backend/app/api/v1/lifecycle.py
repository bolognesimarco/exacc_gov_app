from fastapi import APIRouter, Depends

from app.api.deps import get_ready_store
from app.data.store import ExcelSnapshotStore
from app.schemas.lifecycle import LifecycleResponse
from app.services.queries import query_lifecycle

router = APIRouter(prefix="/lifecycle", tags=["lifecycle"])


@router.get("", response_model=LifecycleResponse)
def get_lifecycle(store: ExcelSnapshotStore = Depends(get_ready_store)) -> LifecycleResponse:
    return query_lifecycle(store)
