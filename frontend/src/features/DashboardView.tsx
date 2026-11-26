import { AlertTriangle, CheckCircle2, Layers, Server, ShieldAlert } from "lucide-react";
import type { BreakdownItem, ReconciliationStatus } from "../api/types";
import { useDashboardKpis } from "../hooks/useDatasets";

interface Props {
  onNavigateReconciliation: (status?: ReconciliationStatus) => void;
  onNavigateLifecycle: () => void;
}

function BreakdownCard({ title, items }: { title: string; items: BreakdownItem[] }) {
  return (
    <div className="card">
      <h3 className="card-title">
        <span>{title}</span>
        <span className="cell-muted">Primarie in scope</span>
      </h3>
      {items.length === 0 ? (
        <div className="empty-state">Nessun dato disponibile</div>
      ) : (
        items.map((item) => {
          const total = Math.max(item.total, 1);
          const donePct = (item.completed / total) * 100;
          const progPct = (item.in_progress / total) * 100;
          const planPct = (item.planned / total) * 100;
          return (
            <div className="bar-row" key={item.label}>
              <div className="bar-header">
                <strong>{item.label}</strong>
                <span className="cell-muted">
                  {item.completed} done · {item.in_progress} in corso · {item.planned} pianificate ({item.total} tot)
                </span>
              </div>
              <div className="bar-track">
                <div className="bar-seg-done" style={{ width: `${donePct}%` }} />
                <div className="bar-seg-prog" style={{ width: `${progPct}%` }} />
                <div className="bar-seg-plan" style={{ width: `${planPct}%` }} />
              </div>
            </div>
          );
        })
      )}
    </div>
  );
}

export function DashboardView({ onNavigateReconciliation, onNavigateLifecycle }: Props) {
  const { data: kpi, isLoading, isError, error } = useDashboardKpis();

  if (isLoading) return <div className="card">Caricamento KPI in corso...</div>;
  if (isError || !kpi) {
    return (
      <div className="alert-box alert-error">
        Errore caricamento dashboard: {error instanceof Error ? error.message : "Errore sconosciuto"}
      </div>
    );
  }

  const rc = kpi.reconciliation_counts;
  const reconIssues = rc.mismatch + rc.missing_booking + rc.out_of_scope_booked + rc.orphan_booking;

  return (
    <div>
      {/* Executive KPI Row */}
      <div className="kpi-grid">
        <div className="card">
          <div className="kpi-label">Avanzamento Primarie</div>
          <div className="kpi-value" style={{ color: "var(--success)" }}>
            {kpi.completion_pct}%
          </div>
          <div className="kpi-sub">
            {kpi.migrated_completed} / {kpi.in_scope_primaries} completate · {kpi.migrated_in_progress} in corso
          </div>
        </div>

        <div className="card">
          <div className="kpi-label">Record Governance</div>
          <div className="kpi-value">{kpi.total_records}</div>
          <div className="kpi-sub">
            {kpi.distinct_source_instances} istanze distinte · {kpi.shared_instances_count} condivise
          </div>
        </div>

        <div
          className="card"
          style={{ cursor: "pointer" }}
          onClick={() => onNavigateReconciliation(reconIssues > 0 ? "MISMATCH" : "ALIGNED")}
        >
          <div className="kpi-label">Conciliazione Excel 1 vs 2</div>
          <div className="kpi-value" style={{ color: reconIssues > 0 ? "var(--warning)" : "var(--success)" }}>
            {rc.aligned} OK / {reconIssues} Alert
          </div>
          <div className="kpi-sub">
            {rc.mismatch} mismatch · {rc.missing_booking} non prenotate · {rc.out_of_scope_booked + rc.orphan_booking} anomalie
          </div>
        </div>

        <div className="card" style={{ cursor: "pointer" }} onClick={onNavigateLifecycle}>
          <div className="kpi-label">Secondarie & Unused</div>
          <div className="kpi-value" style={{ color: "var(--primary)" }}>
            {kpi.secondaries_ready_to_decommission} pronte
          </div>
          <div className="kpi-sub">
            {kpi.secondaries_blocked_by_primary} bloccate da primaria · {kpi.unused_pending_decommission} Unused da dismettere
          </div>
        </div>
      </div>

      {/* Scope & Reconciliation Quick Summary */}
      <div className="two-col">
        <div className="card">
          <h3 className="card-title">
            <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <Layers size={16} /> Distribuzione Scope (da Notes)
            </span>
          </h3>
          <div className="kpi-grid" style={{ marginBottom: 0, gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))" }}>
            <div>
              <div className="kpi-label">Primarie ExaCC</div>
              <div className="kpi-value" style={{ fontSize: 22 }}>{kpi.scope_breakdown.in_scope_primary}</div>
            </div>
            <div>
              <div className="kpi-label">Secondarie</div>
              <div className="kpi-value" style={{ fontSize: 22 }}>{kpi.scope_breakdown.in_scope_secondary}</div>
            </div>
            <div>
              <div className="kpi-label">PRE OBSO</div>
              <div className="kpi-value" style={{ fontSize: 22, color: "var(--purple)" }}>{kpi.scope_breakdown.pre_obso}</div>
            </div>
            <div>
              <div className="kpi-label">Secret</div>
              <div className="kpi-value" style={{ fontSize: 22, color: "var(--danger)" }}>{kpi.scope_breakdown.secret}</div>
            </div>
            <div>
              <div className="kpi-label">Unused</div>
              <div className="kpi-value" style={{ fontSize: 22, color: "var(--warning)" }}>{kpi.scope_breakdown.unused}</div>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 className="card-title">
            <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <ShieldAlert size={16} /> Azioni Rapide Conciliazione
            </span>
          </h3>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            <button className="btn" onClick={() => onNavigateReconciliation("ALIGNED")}>
              <CheckCircle2 size={15} color="#16a34a" /> Allineate ({rc.aligned})
            </button>
            <button className="btn" onClick={() => onNavigateReconciliation("MISMATCH")}>
              <AlertTriangle size={15} color="#d97706" /> Mismatch ({rc.mismatch})
            </button>
            <button className="btn" onClick={() => onNavigateReconciliation("MISSING_BOOKING")}>
              <Server size={15} color="#0284c7" /> Non Prenotate ({rc.missing_booking})
            </button>
            <button className="btn" onClick={() => onNavigateReconciliation("OUT_OF_SCOPE_BOOKED")}>
              <ShieldAlert size={15} color="#dc2626" /> Anomalie Fuori Scope ({rc.out_of_scope_booked})
            </button>
            <button className="btn" onClick={() => onNavigateReconciliation("ORPHAN_BOOKING")}>
              <AlertTriangle size={15} color="#7c3aed" /> Orfane Excel 2 ({rc.orphan_booking})
            </button>
          </div>
        </div>
      </div>

      {/* Breakdowns */}
      <div className="two-col">
        <BreakdownCard title="Avanzamento per Ambiente (PROD / QUAL / INTEGR)" items={kpi.by_ambiente} />
        <BreakdownCard title="Avanzamento per Wave Mensile (Month)" items={kpi.by_month} />
      </div>

      <div className="two-col">
        <BreakdownCard title="Avanzamento per ITP AP-COE (Produzione)" items={kpi.by_itp_coe} />
        <BreakdownCard title="Avanzamento per TRIBE-UNIT-COE (Applicativo)" items={kpi.by_tribe} />
      </div>
    </div>
  );
}
