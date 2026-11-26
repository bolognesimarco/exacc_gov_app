import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  datasetsApi,
  type GovernanceQueryParams,
  type ReconciliationQueryParams,
} from "../api/datasets";

export const QUERY_KEYS = {
  metadata: ["metadata"] as const,
  kpis: ["dashboard", "kpis"] as const,
  filters: ["governance", "filters"] as const,
  governance: (params: GovernanceQueryParams) => ["governance", "list", params] as const,
  reconciliation: (params: ReconciliationQueryParams) => ["reconciliation", params] as const,
  lifecycle: ["lifecycle"] as const,
};

export function useMetadata() {
  return useQuery({
    queryKey: QUERY_KEYS.metadata,
    queryFn: ({ signal }) => datasetsApi.getMetadata(signal),
    staleTime: 30_000,
  });
}

export function useDashboardKpis() {
  return useQuery({
    queryKey: QUERY_KEYS.kpis,
    queryFn: ({ signal }) => datasetsApi.getDashboardKpis(signal),
    staleTime: 30_000,
  });
}

export function useFilterOptions() {
  return useQuery({
    queryKey: QUERY_KEYS.filters,
    queryFn: ({ signal }) => datasetsApi.getFilterOptions(signal),
    staleTime: 60_000,
  });
}

export function useGovernanceList(params: GovernanceQueryParams) {
  return useQuery({
    queryKey: QUERY_KEYS.governance(params),
    queryFn: ({ signal }) => datasetsApi.getGovernance(params, signal),
    placeholderData: (prev) => prev,
  });
}

export function useReconciliation(params: ReconciliationQueryParams) {
  return useQuery({
    queryKey: QUERY_KEYS.reconciliation(params),
    queryFn: ({ signal }) => datasetsApi.getReconciliation(params, signal),
    placeholderData: (prev) => prev,
  });
}

export function useLifecycle() {
  return useQuery({
    queryKey: QUERY_KEYS.lifecycle,
    queryFn: ({ signal }) => datasetsApi.getLifecycle(signal),
    staleTime: 30_000,
  });
}

export function useReloadWorkbooks() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (apiKey: string) => datasetsApi.reloadWorkbooks(apiKey),
    onSuccess: () => {
      qc.invalidateQueries();
    },
  });
}

export function useUploadWorkbooks() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (args: { apiKey: string; govFile?: File | null; invFile?: File | null }) =>
      datasetsApi.uploadWorkbooks(args.apiKey, args.govFile, args.invFile),
    onSuccess: () => {
      qc.invalidateQueries();
    },
  });
}
