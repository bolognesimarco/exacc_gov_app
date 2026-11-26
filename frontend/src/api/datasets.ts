import { apiFetch, buildQueryString } from "./client";
import type {
  DashboardKPIs,
  DatasetMetadata,
  FilterOptionsResponse,
  GovernanceRecord,
  LifecycleResponse,
  PaginatedResponse,
  ReconciliationResponse,
  ReloadResponse,
} from "./types";

export interface GovernanceQueryParams {
  search?: string;
  ambiente?: string;
  itp_ap_coe?: string;
  itp_ap_coe_team?: string;
  tribe_unit_coe?: string;
  month?: string;
  status_activity?: string;
  status_dismissione?: string;
  scope_category?: string;
  instance_role?: string;
  shared_only?: boolean;
  sort_by?: string;
  sort_dir?: "asc" | "desc";
  limit?: number;
  offset?: number;
}

export interface ReconciliationQueryParams {
  status?: string;
  ambiente?: string;
  itp_ap_coe?: string;
  tribe_unit_coe?: string;
  search?: string;
  limit?: number;
  offset?: number;
}

export const datasetsApi = {
  getMetadata: (signal?: AbortSignal) =>
    apiFetch<DatasetMetadata>("/metadata", { signal }),

  getDashboardKpis: (signal?: AbortSignal) =>
    apiFetch<DashboardKPIs>("/dashboard/kpis", { signal }),

  getFilterOptions: (signal?: AbortSignal) =>
    apiFetch<FilterOptionsResponse>("/governance/filters", { signal }),

  getGovernance: (params: GovernanceQueryParams, signal?: AbortSignal) =>
    apiFetch<PaginatedResponse<GovernanceRecord>>(
      `/governance${buildQueryString({ ...params })}`,
      { signal }
    ),

  getReconciliation: (params: ReconciliationQueryParams, signal?: AbortSignal) =>
    apiFetch<ReconciliationResponse>(
      `/reconciliation${buildQueryString({ ...params })}`,
      { signal }
    ),

  getLifecycle: (signal?: AbortSignal) =>
    apiFetch<LifecycleResponse>("/lifecycle", { signal }),

  reloadWorkbooks: (apiKey: string) =>
    apiFetch<ReloadResponse>("/admin/reload", {
      method: "POST",
      headers: { "X-Admin-Api-Key": apiKey },
    }),

  uploadWorkbooks: (apiKey: string, govFile?: File | null, invFile?: File | null) => {
    const form = new FormData();
    if (govFile) form.append("governance_file", govFile);
    if (invFile) form.append("inventory_file", invFile);
    return apiFetch<ReloadResponse>("/admin/upload", {
      method: "POST",
      headers: { "X-Admin-Api-Key": apiKey },
      body: form,
    });
  },
};
