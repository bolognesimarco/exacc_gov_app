from fastapi import APIRouter

from app.api.v1 import admin, dashboard, governance, health, lifecycle, reconciliation

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health.metadata_router)
api_v1_router.include_router(dashboard.router)
api_v1_router.include_router(governance.router)
api_v1_router.include_router(reconciliation.router)
api_v1_router.include_router(lifecycle.router)
api_v1_router.include_router(admin.router)
