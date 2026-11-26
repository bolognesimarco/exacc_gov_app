import secrets

from fastapi import Depends, Header, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.data.store import ExcelSnapshotStore


def get_store(request: Request) -> ExcelSnapshotStore:
    store: ExcelSnapshotStore = request.app.state.store
    return store


def get_ready_store(store: ExcelSnapshotStore = Depends(get_store)) -> ExcelSnapshotStore:
    if not store.is_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=store.last_error or "Excel dataset snapshot is not loaded",
        )
    return store


def verify_admin_key(
    request: Request,
    x_admin_api_key: str | None = Header(default=None, alias="X-Admin-Api-Key"),
) -> None:
    settings: Settings = getattr(request.app.state, "settings", None) or get_settings()
    if not x_admin_api_key or not secrets.compare_digest(x_admin_api_key, settings.admin_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Admin-Api-Key header",
        )
