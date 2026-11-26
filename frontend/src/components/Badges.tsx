import type {
  DecommissionReadiness,
  InstanceRole,
  ReconciliationStatus,
  ScopeCategory,
} from "../api/types";

export function ScopeBadge({ scope }: { scope: ScopeCategory | string | null }) {
  switch (scope) {
    case "IN_SCOPE":
      return <span className="badge badge-info">In Scope ExaCC</span>;
    case "PRE_OBSO":
      return <span className="badge badge-purple">PRE OBSO</span>;
    case "SECRET":
      return <span className="badge badge-danger">Secret (Esclusa)</span>;
    case "UNUSED":
      return <span className="badge badge-warning">Unused (Dismissione)</span>;
    default:
      return <span className="badge badge-neutral">{scope || "N/A"}</span>;
  }
}

export function RoleBadge({ role }: { role: InstanceRole | string | null }) {
  switch (role) {
    case "PRIMARY":
      return <span className="badge badge-info">Primaria</span>;
    case "SECONDARY":
      return <span className="badge badge-neutral">Secondaria</span>;
    default:
      return <span className="badge badge-neutral">—</span>;
  }
}

export function EnvBadge({ env }: { env: string | null }) {
  const up = (env || "").toUpperCase();
  if (up === "PROD") return <span className="badge badge-danger">PROD</span>;
  if (up === "QUAL") return <span className="badge badge-warning">QUAL</span>;
  if (up === "INTEGR") return <span className="badge badge-info">INTEGR</span>;
  return <span className="badge badge-neutral">{env || "—"}</span>;
}

export function ActivityBadge({ status }: { status: string | null }) {
  const low = (status || "").toLowerCase();
  if (low === "completed") return <span className="badge badge-success">Completed</span>;
  if (low === "in progress") return <span className="badge badge-info">In Progress</span>;
  if (low === "planned") return <span className="badge badge-neutral">Planned</span>;
  if (low === "excluded") return <span className="badge badge-purple">Excluded</span>;
  if (low === "to decommission") return <span className="badge badge-warning">To Decommission</span>;
  return <span className="badge badge-neutral">{status || "—"}</span>;
}

export function ReconciliationBadge({ status }: { status: ReconciliationStatus }) {
  switch (status) {
    case "ALIGNED":
      return <span className="badge badge-success">Allineata</span>;
    case "MISMATCH":
      return <span className="badge badge-warning">Mismatch</span>;
    case "MISSING_BOOKING":
      return <span className="badge badge-info">Non Prenotata</span>;
    case "OUT_OF_SCOPE_BOOKED":
      return <span className="badge badge-danger">Anomalia (Fuori Scope)</span>;
    case "ORPHAN_BOOKING":
      return <span className="badge badge-purple">Orfana (Solo Excel 2)</span>;
    case "NOT_APPLICABLE":
      return <span className="badge badge-neutral">N/A</span>;
  }
}

export function ReadinessBadge({ readiness }: { readiness: DecommissionReadiness }) {
  switch (readiness) {
    case "DONE":
      return <span className="badge badge-success">Dismessa</span>;
    case "IN_PROGRESS":
      return <span className="badge badge-info">Dismissione in corso</span>;
    case "READY":
      return <span className="badge badge-warning">Pronta (Primaria migrata)</span>;
    case "BLOCKED_BY_PRIMARY":
      return <span className="badge badge-danger">Bloccata da Primaria</span>;
  }
}
