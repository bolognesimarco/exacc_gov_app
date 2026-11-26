import { useEffect, useState } from "react";
import { AlertTriangle, RotateCcw, Search } from "lucide-react";
import type { ReconciliationStatus } from "../api/types";
import { EnvBadge, ReconciliationBadge, RoleBadge, ScopeBadge } from "../components/Badges";
import { useFilterOptions, useReconciliation } from "../hooks/useDatasets";

interface Props {
  initialStatus?: ReconciliationStatus | "";
}

const STATUS_TABS: { key: ReconciliationStatus | ""; label: string; summaryKey?: keyof NonNullable<ReturnType<typeof useReconciliation>["data"]>["summary"] }[] = [
  { key: "", label: "Tutte" },
  { key: "MISMATCH", label: "Mismatch", summaryKey: "mismatch" },
  { key: "MISSING_BOOKING", label: "Non Prenotate", summaryKey: "missing_booking" },
  { key: "OUT_OF_SCOPE_BOOKED", label: "Anomalie Fuori Scope", summaryKey: "out_of_scope_booked" },
  { key: "ORPHAN_BOOKING", label: "Orfane (Solo Excel 2)", summaryKey: "orphan_booking" },
  { key: "ALIGNED", label: "Allineate", summaryKey: "aligned" },
  { key: "NOT_APPLICABLE", label: "N/A (Escluse/Sec.)", summaryKey: "not_applicable" },
];

export function ReconciliationView({ initialStatus = "" }: Props) {
  const [status, setStatus] = useState<ReconciliationStatus | "">(initialStatus);
  const [ambiente, setAmbiente] = useState("");
  const [itpCoe, setItpCoe] = useState("");
  const [tribe, setTribe] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");

  useEffect(() => {
    setStatus(initialStatus);
  }, [initialStatus]);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(searchInput), 280);
    return () => clearTimeout(t);
  }, [searchInput]);

  const { data: opts } = useFilterOptions();
  const { data, isLoading, isError, error } = useReconciliation({
    status: status || undefined,
    ambiente: ambiente || undefined,
    itp_ap_coe: itpCoe || undefined,
    tribe_unit_coe: tribe || undefined,
    search: debouncedSearch || undefined,
    limit: 200,
    offset: 0,
  });

  const summary = data?.summary;
  const totalAll = summary
    ? summary.aligned +
      summary.mismatch +
      summary.missing_booking +
      summary.out_of_scope_booked +
      summary.orphan_booking +
      summary.not_applicable
    : 0;

  return (
    <div>
      {/* Status Summary Tabs */}
      <div className="pill-tabs">
        {STATUS_TABS.map((tab) => {
          const count = tab.summaryKey && summary ? summary[tab.summaryKey] : totalAll;
          return (
            <button
              key={tab.key || "ALL"}
              className={`pill-tab ${status === tab.key ? "active" : ""}`}
              onClick={() => setStatus(tab.key)}
            >
              <span>{tab.label}</span>
              <span className="pill-count">{count}</span>
            </button>
          );
        })}
      </div>

      {/* Filters */}
      <div className="filter-bar">
        <div style={{ position: "relative", minWidth: 240, flex: "1 1 240px" }}>
          <Search
            size={15}
            style={{ position: "absolute", left: 10, top: 10, color: "var(--text-muted)" }}
          />
          <input
            className="input"
            style={{ width: "100%", paddingLeft: 32 }}
            placeholder="Cerca SID, App Name / REFI, Descrizione..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
          />
        </div>

        <select className="select" value={ambiente} onChange={(e) => setAmbiente(e.target.value)}>
          <option value="">Tutti gli Ambienti</option>
          {opts?.ambienti.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>

        <select className="select" value={itpCoe} onChange={(e) => setItpCoe(e.target.value)}>
          <option value="">Tutti ITP AP-COE</option>
          {opts?.itp_ap_coes.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>

        <select className="select" value={tribe} onChange={(e) => setTribe(e.target.value)}>
          <option value="">Tutte le Tribe</option>
          {opts?.tribe_unit_coes.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>

        <button
          className="btn"
          onClick={() => {
            setStatus("");
            setAmbiente("");
            setItpCoe("");
            setTribe("");
            setSearchInput("");
            setDebouncedSearch("");
          }}
        >
          <RotateCcw size={14} /> Reset
        </button>
      </div>

      {isError && (
        <div className="alert-box alert-error">
          Errore nel caricamento conciliazione: {error instanceof Error ? error.message : "Errore sconosciuto"}
        </div>
      )}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Esito Conciliazione</th>
              <th>Excel 1 — Governance (Source Istance / Host / REFI)</th>
              <th>Excel 2 — Prenotazione (Oracle Sid / Cluster / App)</th>
              <th>Env</th>
              <th>Data Governance vs Booking</th>
              <th>Discrepanze & Dettagli</th>
            </tr>
          </thead>
          <tbody>
            {isLoading && !data ? (
              <tr>
                <td colSpan={6} className="empty-state">Calcolo conciliazione in corso...</td>
              </tr>
            ) : !data || data.items.length === 0 ? (
              <tr>
                <td colSpan={6} className="empty-state">Nessuna riga trovata per i filtri selezionati.</td>
              </tr>
            ) : (
              data.items.map((item, idx) => {
                const govEffDate = item.gov_replan_date || item.gov_migration_date;
                const dateDiff =
                  item.status === "MISMATCH" && (govEffDate || "") !== (item.inv_migration_date || "");
                const hostDiff =
                  item.status === "MISMATCH" &&
                  (item.gov_source_hostname || "").toUpperCase() !==
                    (item.inv_source_cluster_name || "").toUpperCase();

                return (
                  <tr key={`${item.record_id || "orphan"}-${item.inv_source_oracle_sid || idx}-${idx}`}>
                    <td>
                      <ReconciliationBadge status={item.status} />
                      {item.scope_category && (
                        <div style={{ display: "flex", gap: 4, marginTop: 6, flexWrap: "wrap" }}>
                          <ScopeBadge scope={item.scope_category} />
                          <RoleBadge role={item.instance_role} />
                        </div>
                      )}
                    </td>

                    <td>
                      {item.record_id ? (
                        <>
                          <div className="cell-mono" style={{ fontWeight: 600 }}>
                            {item.gov_source_instance} <span className="cell-muted">({item.record_id})</span>
                          </div>
                          <div className={hostDiff ? "cell-diff" : "cell-muted"}>
                            {item.gov_source_hostname || "—"}
                          </div>
                          <div className="cell-muted">
                            {item.gov_refi_code} · {item.application} — {item.gov_app_description}
                          </div>
                          <div className="cell-muted">
                            COE: {item.gov_itp_ap_coe || "—"} · Tribe: {item.gov_tribe_unit_coe || "—"}
                          </div>
                        </>
                      ) : (
                        <span className="cell-muted">Assente in Excel 1 (Governance)</span>
                      )}
                    </td>

                    <td>
                      {item.inv_source_oracle_sid ? (
                        <>
                          <div className="cell-mono" style={{ fontWeight: 600 }}>
                            {item.inv_source_oracle_sid}
                          </div>
                          <div className={hostDiff ? "cell-diff" : "cell-muted"}>
                            {item.inv_source_cluster_name || "—"}
                          </div>
                          <div className="cell-muted">
                            {item.inv_app_name} — {item.inv_app_description}
                          </div>
                        </>
                      ) : (
                        <span className="cell-muted">Nessuna prenotazione in Excel 2</span>
                      )}
                    </td>

                    <td>
                      <EnvBadge env={item.gov_ambiente || item.inv_env_name} />
                    </td>

                    <td>
                      <div className="cell-mono">
                        <span className="cell-muted">Gov: </span>
                        <span className={dateDiff ? "cell-diff" : ""}>
                          {govEffDate || `Wave ${item.gov_month || "TBD"}`}
                        </span>
                      </div>
                      {item.gov_replan_date && (
                        <div className="cell-muted" style={{ fontSize: 11 }}>
                          (Orig.: {item.gov_migration_date || "—"}, Replan: {item.gov_replan_date})
                        </div>
                      )}
                      <div className="cell-mono" style={{ marginTop: 4 }}>
                        <span className="cell-muted">Book: </span>
                        <span className={dateDiff ? "cell-diff" : ""}>
                          {item.inv_migration_date || "—"}
                        </span>
                      </div>
                    </td>

                    <td>
                      {item.discrepancies.length === 0 ? (
                        <span className="cell-muted">Nessuna anomalia</span>
                      ) : (
                        <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                          {item.discrepancies.map((d, i) => (
                            <div
                              key={i}
                              style={{ display: "flex", alignItems: "flex-start", gap: 5, fontSize: 12.5, color: "#92400e" }}
                            >
                              <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: 2 }} />
                              <span>{d}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
