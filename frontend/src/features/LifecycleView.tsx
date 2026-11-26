import { useState } from "react";
import { GitBranch, Share2, Trash2 } from "lucide-react";
import { ActivityBadge, EnvBadge, ReadinessBadge } from "../components/Badges";
import { useLifecycle } from "../hooks/useDatasets";

type SubTab = "secondaries" | "unused" | "shared";

export function LifecycleView() {
  const [tab, setTab] = useState<SubTab>("secondaries");
  const { data, isLoading, isError, error } = useLifecycle();

  if (isLoading) return <div className="card">Caricamento stato secondarie e dismissioni...</div>;
  if (isError || !data) {
    return (
      <div className="alert-box alert-error">
        Errore caricamento ciclo di vita: {error instanceof Error ? error.message : "Errore sconosciuto"}
      </div>
    );
  }

  return (
    <div>
      <div className="pill-tabs">
        <button
          className={`pill-tab ${tab === "secondaries" ? "active" : ""}`}
          onClick={() => setTab("secondaries")}
        >
          <GitBranch size={14} /> Istanze Secondarie
          <span className="pill-count">{data.secondaries.length}</span>
        </button>
        <button
          className={`pill-tab ${tab === "unused" ? "active" : ""}`}
          onClick={() => setTab("unused")}
        >
          <Trash2 size={14} /> Istanze Unused (Da Dismettere)
          <span className="pill-count">{data.unused_items.length}</span>
        </button>
        <button
          className={`pill-tab ${tab === "shared" ? "active" : ""}`}
          onClick={() => setTab("shared")}
        >
          <Share2 size={14} /> Istanze Condivise & Disassociazioni
          <span className="pill-count">{data.shared_instances.length}</span>
        </button>
      </div>

      {tab === "secondaries" && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID / Istanza Secondaria</th>
                <th>Application & Env</th>
                <th>Primaria Collegata</th>
                <th>Stato Primaria</th>
                <th>Idoneità Dismissione</th>
                <th>Status Dismissione</th>
                <th>COE / Tribe</th>
              </tr>
            </thead>
            <tbody>
              {data.secondaries.length === 0 ? (
                <tr>
                  <td colSpan={7} className="empty-state">Nessuna istanza secondaria censita.</td>
                </tr>
              ) : (
                data.secondaries.map((s) => (
                  <tr key={s.record_id}>
                    <td>
                      <div className="cell-mono" style={{ fontWeight: 600 }}>{s.source_instance}</div>
                      <div className="cell-muted">{s.record_id}</div>
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{s.application}</div>
                      <div style={{ marginTop: 4 }}><EnvBadge env={s.ambiente} /></div>
                    </td>
                    <td>
                      <div className="cell-mono" style={{ fontWeight: 600 }}>{s.linked_primary_sid || "Non indicata"}</div>
                      <div className="cell-muted">{s.primary_record_id || "—"}</div>
                    </td>
                    <td>
                      <ActivityBadge status={s.primary_status_activity} />
                      <div className="cell-muted" style={{ marginTop: 4 }}>
                        Data: {s.primary_migration_date || "—"}
                      </div>
                    </td>
                    <td><ReadinessBadge readiness={s.readiness} /></td>
                    <td>
                      <div>{s.status_dismissione || "—"}</div>
                      <div className="cell-muted">Richiesta: {s.richiesta_dismissione || "—"}</div>
                    </td>
                    <td>
                      <div>{s.itp_ap_coe || "—"}</div>
                      <div className="cell-muted">{s.tribe_unit_coe || "—"}</div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === "unused" && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID / Istanza</th>
                <th>Application & Env</th>
                <th>Wave (Month)</th>
                <th>Richiesta / Status Dismissione</th>
                <th>COE / Tribe</th>
                <th>Notes</th>
              </tr>
            </thead>
            <tbody>
              {data.unused_items.length === 0 ? (
                <tr>
                  <td colSpan={6} className="empty-state">Nessuna istanza Unused trovata.</td>
                </tr>
              ) : (
                data.unused_items.map((u) => (
                  <tr key={u.record_id}>
                    <td>
                      <div className="cell-mono" style={{ fontWeight: 600 }}>{u.source_instance}</div>
                      <div className="cell-muted">{u.record_id}</div>
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{u.application}</div>
                      <div style={{ marginTop: 4 }}><EnvBadge env={u.ambiente} /></div>
                    </td>
                    <td className="cell-mono">{u.month || "—"}</td>
                    <td>
                      <div>{u.status_dismissione || "—"}</div>
                      <div className="cell-muted">Richiesta: {u.richiesta_dismissione || "—"}</div>
                    </td>
                    <td>
                      <div>{u.itp_ap_coe || "—"}</div>
                      <div className="cell-muted">{u.tribe_unit_coe || "—"}</div>
                    </td>
                    <td style={{ maxWidth: 320 }}>{u.notes || "—"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === "shared" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {data.shared_instances.length === 0 ? (
            <div className="card empty-state">Nessuna istanza condivisa tra più applicazioni.</div>
          ) : (
            data.shared_instances.map((sh) => (
              <div className="card" key={`${sh.source_instance}-${sh.ambiente}`}>
                <div className="card-title">
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                    <span className="cell-mono" style={{ fontSize: 15 }}>{sh.source_instance}</span>
                    <EnvBadge env={sh.ambiente} />
                    <span className="badge badge-purple">{sh.shared_app_count} applicazioni collegate</span>
                  </span>
                  <span className="cell-muted">
                    Dismissione possibile solo dopo disassociazione di tutte le app
                  </span>
                </div>

                <div className="table-wrap" style={{ boxShadow: "none" }}>
                  <table>
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Application / REFI</th>
                        <th>Migration Date</th>
                        <th>Status Activity</th>
                        <th>Status Dismissione / Disassociazione</th>
                        <th>Notes</th>
                      </tr>
                    </thead>
                    <tbody>
                      {sh.records.map((rec) => (
                        <tr key={rec.record_id || Math.random()}>
                          <td className="cell-mono">{rec.record_id}</td>
                          <td>
                            <strong>{rec.application}</strong>{" "}
                            <span className="cell-muted">({rec.refi_code})</span>
                          </td>
                          <td className="cell-mono">{rec.migration_date || "—"}</td>
                          <td><ActivityBadge status={rec.status_activity || null} /></td>
                          <td><strong>{rec.status_dismissione || "—"}</strong></td>
                          <td className="cell-muted">{rec.notes || "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
