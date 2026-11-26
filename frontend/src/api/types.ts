export type ScopeCategory = "IN_SCOPE" | "PRE_OBSO" | "SECRET" | "UNUSED";
export type InstanceRole = "PRIMARY" | "SECONDARY" | "UNKNOWN";

export type ReconciliationStatus =
  | "ALIGNED"
  | "MISMATCH"
  | "MISSING_BOOKING"
  | "OUT_OF_SCOPE_BOOKED"
  | "ORPHAN_BOOKING"
  | "NOT_APPLICABLE";

export type DecommissionReadiness =
  | "DONE"
  | "IN_PROGRESS"
  | "READY"
  | "BLOCKED_BY_PRIMARY";

export interface DatasetMetadata {
  dataset_version: string;
  loaded_at: string;
  governance_rows: number;
  inventory_rows: number;
  governance_file: string;
  inventory_file: string;
  warnings: string[];
}

export interface ReloadResponse {
  status: string;
  metadata: DatasetMetadata;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: int;
  limit: int;
  offset: int;
  dataset_version: string;
}

type int = number;

export interface GovernanceRecord {
  record_id: string;
  application: string | null;
  source_instance: string | null;
  source_hostname: string | null;
  target_instance: string | null;
  target_hostname: string | null;
  obsolescenza: string | null;
  tibco: string | null;
  datastage: string | null;
  refi_code: string | null;
  nome_sigla_servizio: string | null;
  ambiente: string | null;
  prod_no_prod: string | null;
  porta: string | null;
  ciat_continuity_level: string | null;
  ciat_confidentiality: string | null;
  tribe_unit_coe: string | null;
  tribe_unit_coe_resp: string | null;
  itp_ap_coe: string | null;
  itp_ap_coe_resp: string | null;
  itp_ap_coe_team: string | null;
  itp_ap_coe_team_resp: string | null;
  responsabile_applicativo: string | null;
  migration_date: string | null;
  replan_date: string | null;
  dry_run: string | null;
  status_activity: string | null;
  month: string | null;
  notes: string | null;
  change_produzione: string | null;
  macro_categoria: string | null;
  richiesta_dismissione: string | null;
  status_dismissione: string | null;
  email_mandata: string | null;
  richiesta_flussi: string | null;
  apertura_flussi: string | null;
  cft: string | null;
  confermata: string | null;
  scope_category: ScopeCategory;
  instance_role: InstanceRole;
  linked_primary_sid: string | null;
  is_shared_instance: boolean;
  shared_app_count: number;
}

export interface FilterOptionsResponse {
  ambienti: string[];
  itp_ap_coes: string[];
  itp_ap_coe_teams: string[];
  tribe_unit_coes: string[];
  months: string[];
  status_activities: string[];
  status_dismissioni: string[];
  scope_categories: string[];
  instance_roles: string[];
  macro_categorie: string[];
  dataset_version: string;
}

export interface BreakdownItem {
  label: string;
  total: number;
  completed: number;
  in_progress: number;
  planned: number;
}

export interface ScopeBreakdown {
  in_scope_primary: number;
  in_scope_secondary: number;
  pre_obso: number;
  secret: number;
  unused: number;
}

export interface ReconciliationCounts {
  aligned: number;
  mismatch: number;
  missing_booking: number;
  out_of_scope_booked: number;
  orphan_booking: number;
  not_applicable: number;
}

export interface DashboardKPIs {
  dataset_version: string;
  total_records: number;
  distinct_source_instances: number;
  shared_instances_count: number;
  in_scope_primaries: number;
  migrated_completed: number;
  migrated_in_progress: number;
  migrated_planned: number;
  completion_pct: number;
  secondaries_ready_to_decommission: number;
  secondaries_blocked_by_primary: number;
  unused_pending_decommission: number;
  scope_breakdown: ScopeBreakdown;
  reconciliation_counts: ReconciliationCounts;
  by_ambiente: BreakdownItem[];
  by_month: BreakdownItem[];
  by_itp_coe: BreakdownItem[];
  by_tribe: BreakdownItem[];
}

export interface ReconciliationItem {
  status: ReconciliationStatus;
  discrepancies: string[];
  record_id: string | null;
  application: string | null;
  gov_source_instance: string | null;
  gov_source_hostname: string | null;
  gov_refi_code: string | null;
  gov_app_description: string | null;
  gov_ambiente: string | null;
  gov_migration_date: string | null;
  gov_replan_date: string | null;
  gov_month: string | null;
  gov_status_activity: string | null;
  gov_itp_ap_coe: string | null;
  gov_tribe_unit_coe: string | null;
  scope_category: string | null;
  instance_role: string | null;
  inv_source_oracle_sid: string | null;
  inv_source_cluster_name: string | null;
  inv_app_name: string | null;
  inv_app_description: string | null;
  inv_env_name: string | null;
  inv_migration_date: string | null;
}

export interface ReconciliationSummary {
  aligned: number;
  mismatch: number;
  missing_booking: number;
  out_of_scope_booked: number;
  orphan_booking: number;
  not_applicable: number;
}

export interface ReconciliationResponse {
  items: ReconciliationItem[];
  total: number;
  limit: number;
  offset: number;
  summary: ReconciliationSummary;
  dataset_version: string;
}

export interface SecondaryLifecycleItem {
  record_id: string;
  application: string | null;
  source_instance: string | null;
  ambiente: string | null;
  itp_ap_coe: string | null;
  itp_ap_coe_team: string | null;
  tribe_unit_coe: string | null;
  status_dismissione: string | null;
  richiesta_dismissione: string | null;
  notes: string | null;
  linked_primary_sid: string | null;
  primary_record_id: string | null;
  primary_status_activity: string | null;
  primary_migration_date: string | null;
  readiness: DecommissionReadiness;
}

export interface UnusedLifecycleItem {
  record_id: string;
  application: string | null;
  source_instance: string | null;
  ambiente: string | null;
  itp_ap_coe: string | null;
  tribe_unit_coe: string | null;
  month: string | null;
  richiesta_dismissione: string | null;
  status_dismissione: string | null;
  notes: string | null;
}

export interface SharedInstanceItem {
  source_instance: string;
  ambiente: string;
  shared_app_count: number;
  applications: string[];
  records: Record<string, string | null>[];
}

export interface LifecycleResponse {
  dataset_version: string;
  secondaries: SecondaryLifecycleItem[];
  unused_items: UnusedLifecycleItem[];
  shared_instances: SharedInstanceItem[];
}
