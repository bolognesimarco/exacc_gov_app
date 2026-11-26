from typing import Literal

from pydantic import BaseModel

ReconciliationStatus = Literal[
    "ALIGNED",
    "MISMATCH",
    "MISSING_BOOKING",
    "OUT_OF_SCOPE_BOOKED",
    "ORPHAN_BOOKING",
    "NOT_APPLICABLE",
]


class ReconciliationItem(BaseModel):
    status: ReconciliationStatus
    discrepancies: list[str]

    # Governance side (Excel 1)
    record_id: str | None = None
    application: str | None = None
    gov_source_instance: str | None = None
    gov_source_hostname: str | None = None
    gov_refi_code: str | None = None
    gov_app_description: str | None = None
    gov_ambiente: str | None = None
    gov_migration_date: str | None = None
    gov_replan_date: str | None = None
    gov_month: str | None = None
    gov_status_activity: str | None = None
    gov_itp_ap_coe: str | None = None
    gov_tribe_unit_coe: str | None = None
    scope_category: str | None = None
    instance_role: str | None = None

    # Booking / Inventory side (Excel 2)
    inv_source_oracle_sid: str | None = None
    inv_source_cluster_name: str | None = None
    inv_app_name: str | None = None
    inv_app_description: str | None = None
    inv_env_name: str | None = None
    inv_migration_date: str | None = None


class ReconciliationSummary(BaseModel):
    aligned: int
    mismatch: int
    missing_booking: int
    out_of_scope_booked: int
    orphan_booking: int
    not_applicable: int


class ReconciliationResponse(BaseModel):
    items: list[ReconciliationItem]
    total: int
    limit: int
    offset: int
    summary: ReconciliationSummary
    dataset_version: str
