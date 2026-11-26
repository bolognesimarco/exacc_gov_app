import { useState } from "react";
import {
  Database,
  GitCompareArrows,
  LayoutDashboard,
  RefreshCw,
  Server,
  Table2,
  Trash2,
} from "lucide-react";
import type { ReconciliationStatus } from "./api/types";
import { AdminDataView } from "./features/AdminDataView";
import { DashboardView } from "./features/DashboardView";
import { GovernanceView } from "./features/GovernanceView";
import { LifecycleView } from "./features/LifecycleView";
import { ReconciliationView } from "./features/ReconciliationView";
import { useDashboardKpis, useMetadata } from "./hooks/useDatasets";

type NavPage = "dashboard" | "governance" | "reconciliation" | "lifecycle" | "admin";

const PAGE_TITLES: Record<NavPage, string> = {
  dashboard: "Dashboard KPI Migrazione ExaCC",
  governance: "Governance Istanze Oracle → ExaCC",
  reconciliation: "Conciliazione Excel 1 (Governance) vs Excel 2 (Prenotazioni)",
  lifecycle: "Secondarie, Unused & Istanze Condivise",
  admin: "Gestione Snapshot & Aggiornamento Excel",
};

export function App() {
  const [page, setPage] = useState<NavPage>("dashboard");
  const [reconFilter, setReconFilter] = useState<ReconciliationStatus | "">("");

  const { data: meta } = useMetadata();
  const { data: kpis } = useDashboardKpis();

  const reconAlerts = kpis
    ? kpis.reconciliation_counts.mismatch +
      kpis.reconciliation_counts.missing_booking +
      kpis.reconciliation_counts.out_of_scope_booked +
      kpis.reconciliation_counts.orphan_booking
    : 0;

  const openReconciliation = (status?: ReconciliationStatus) => {
    setReconFilter(status ?? "");
    setPage("reconciliation");
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-icon">
            <Server size={20} />
          </div>
          <div>
            <div className="brand-title">ExaCC Gov</div>
            <div className="brand-subtitle">Oracle Migration Hub</div>
          </div>
        </div>

        <nav className="nav-list">
          <button
            className={`nav-btn ${page === "dashboard" ? "active" : ""}`}
            onClick={() => setPage("dashboard")}
          >
            <LayoutDashboard size={17} /> Dashboard KPI
          </button>

          <button
            className={`nav-btn ${page === "governance" ? "active" : ""}`}
            onClick={() => setPage("governance")}
          >
            <Table2 size={17} /> Governance Istanze
            {meta && <span className="nav-badge">{meta.governance_rows}</span>}
          </button>

          <button
            className={`nav-btn ${page === "reconciliation" ? "active" : ""}`}
            onClick={() => openReconciliation()}
          >
            <GitCompareArrows size={17} /> Conciliazione
            {reconAlerts > 0 && <span className="nav-badge alert">{reconAlerts}</span>}
          </button>

          <button
            className={`nav-btn ${page === "lifecycle" ? "active" : ""}`}
            onClick={() => setPage("lifecycle")}
          >
            <Trash2 size={17} /> Secondarie & Dismissioni
          </button>

          <button
            className={`nav-btn ${page === "admin" ? "active" : ""}`}
            onClick={() => setPage("admin")}
          >
            <RefreshCw size={17} /> Reload / Upload Excel
          </button>
        </nav>

        <div className="sidebar-footer">
          <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4 }}>
            <Database size={13} />
            <span>Snapshot attivo</span>
          </div>
          {meta ? (
            <>
              <div>
                Versione: <code>{meta.dataset_version}</code>
              </div>
              <div>
                Gov: {meta.governance_rows} · Book: {meta.inventory_rows}
              </div>
            </>
          ) : (
            <div>In connessione...</div>
          )}
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <h1>{PAGE_TITLES[page]}</h1>
          <div className="topbar-meta">
            {meta && (
              <>
                <span>
                  Aggiornato: {new Date(meta.loaded_at).toLocaleString("it-IT")}
                </span>
                <span className="badge badge-success">DB Read-Only OK</span>
              </>
            )}
          </div>
        </header>

        <main className="content">
          {page === "dashboard" && (
            <DashboardView
              onNavigateReconciliation={openReconciliation}
              onNavigateLifecycle={() => setPage("lifecycle")}
            />
          )}
          {page === "governance" && <GovernanceView />}
          {page === "reconciliation" && <ReconciliationView initialStatus={reconFilter} />}
          {page === "lifecycle" && <LifecycleView />}
          {page === "admin" && <AdminDataView />}
        </main>
      </div>
    </div>
  );
}
