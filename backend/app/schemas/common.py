from datetime import datetime

from pydantic import BaseModel


class PaginatedResponse[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int
    dataset_version: str


class DatasetMetadata(BaseModel):
    dataset_version: str
    loaded_at: datetime
    governance_rows: int
    inventory_rows: int
    governance_file: str
    inventory_file: str
    warnings: list[str]


class HealthResponse(BaseModel):
    status: str
    dataset_version: str | None = None
    loaded_at: datetime | None = None
    governance_rows: int | None = None
    inventory_rows: int | None = None
    detail: str | None = None


class ReloadResponse(BaseModel):
    status: str
    metadata: DatasetMetadata


class FilterOptionsResponse(BaseModel):
    ambienti: list[str]
    itp_ap_coes: list[str]
    itp_ap_coe_teams: list[str]
    tribe_unit_coes: list[str]
    months: list[str]
    status_activities: list[str]
    status_dismissioni: list[str]
    scope_categories: list[str]
    instance_roles: list[str]
    macro_categorie: list[str]
    dataset_version: str
