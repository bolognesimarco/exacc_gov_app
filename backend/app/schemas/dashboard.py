from pydantic import BaseModel


class BreakdownItem(BaseModel):
    label: str
    total: int
    completed: int = 0
    in_progress: int = 0
    planned: int = 0


class ScopeBreakdown(BaseModel):
    in_scope_primary: int
    in_scope_secondary: int
    pre_obso: int
    secret: int
    unused: int


class ReconciliationCounts(BaseModel):
    aligned: int
    mismatch: int
    missing_booking: int
    out_of_scope_booked: int
    orphan_booking: int
    not_applicable: int


class DashboardKPIs(BaseModel):
    dataset_version: str
    total_records: int
    distinct_source_instances: int
    shared_instances_count: int
    in_scope_primaries: int
    migrated_completed: int
    migrated_in_progress: int
    migrated_planned: int
    completion_pct: float
    secondaries_ready_to_decommission: int
    secondaries_blocked_by_primary: int
    unused_pending_decommission: int
    scope_breakdown: ScopeBreakdown
    reconciliation_counts: ReconciliationCounts
    by_ambiente: list[BreakdownItem]
    by_month: list[BreakdownItem]
    by_itp_coe: list[BreakdownItem]
    by_tribe: list[BreakdownItem]
