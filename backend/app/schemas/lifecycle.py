from typing import Literal

from pydantic import BaseModel

DecommissionReadiness = Literal["DONE", "IN_PROGRESS", "READY", "BLOCKED_BY_PRIMARY"]


class SecondaryLifecycleItem(BaseModel):
    record_id: str
    application: str | None = None
    source_instance: str | None = None
    ambiente: str | None = None
    itp_ap_coe: str | None = None
    itp_ap_coe_team: str | None = None
    tribe_unit_coe: str | None = None
    status_dismissione: str | None = None
    richiesta_dismissione: str | None = None
    notes: str | None = None
    linked_primary_sid: str | None = None
    primary_record_id: str | None = None
    primary_status_activity: str | None = None
    primary_migration_date: str | None = None
    readiness: DecommissionReadiness


class UnusedLifecycleItem(BaseModel):
    record_id: str
    application: str | None = None
    source_instance: str | None = None
    ambiente: str | None = None
    itp_ap_coe: str | None = None
    tribe_unit_coe: str | None = None
    month: str | None = None
    richiesta_dismissione: str | None = None
    status_dismissione: str | None = None
    notes: str | None = None


class SharedInstanceItem(BaseModel):
    source_instance: str
    ambiente: str
    shared_app_count: int
    applications: list[str]
    records: list[dict[str, str | None]]


class LifecycleResponse(BaseModel):
    dataset_version: str
    secondaries: list[SecondaryLifecycleItem]
    unused_items: list[UnusedLifecycleItem]
    shared_instances: list[SharedInstanceItem]
