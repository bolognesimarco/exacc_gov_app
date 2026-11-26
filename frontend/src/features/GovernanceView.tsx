import { useEffect, useState } from "react";
import { ArrowUpDown, RotateCcw, Search, Share2, X } from "lucide-react";
import type { GovernanceRecord } from "../api/types";
import { ActivityBadge, EnvBadge, RoleBadge, ScopeBadge } from "../components/Badges";
import { useFilterOptions, useGovernanceList } from "../hooks/useDatasets";

const PAGE_SIZE = 25;

function DetailDrawer({ record, onClose }: { record: GovernanceRecord; onClose: () => void }) {
  const sections: { title: string; fields: [string, string | null | undefined][] }[] = [
    {
      title: "Identificazione & Classificazione",
      fields: [
        ["ID", record.record_id],
        ["Application", record.application],
        ["REFI Code", record.refi_code],
        ["Nome Sigla Servizio / Progetto", record.nome_sigla_servizio],
        ["Macro Categoria", record.macro_categoria],
        ["Ambiente / Prod", `${record.ambiente || "—"} (${record.prod_no_prod || "—"})`],
        ["Scope (da Notes)", record.scope_category],
        ["Ruolo (da Notes)", record.instance_role],
        ["Primaria Collegata", record.linked_primary_sid],
        ["Condivisa tra App", record.is_shared_instance ? `Sì (${record.shared_app_count} app)` : "No"],
      ],
    },
    {
      title: "Infrastruttura Sorgente & Target ExaCC",
      fields: [
        ["Source Istance", record.source_instance],
        ["Source Hostname", record.source_hostname],
        ["Target Instance", record.target_instance],
        ["Target Hostname", record.target_hostname],
        ["Porta", record.porta],
        ["Obsolescenza", record.obsolescenza],
        ["Tibco", record.tibco],
        ["Datastage", record.datastage],
        ["CIAT Continuity Level", record.ciat_continuity_level],
        ["CIAT Confidentiality", record.ciat_confidentiality],
      ],
    },
    {
      title: "Ownership & Organizzazione",
      fields: [
        ["TRIBE-UNIT-COE (Owner App)", record.tribe_unit_coe],
        ["TRIBE-UNIT-COE Resp", record.tribe_unit_coe_resp],
        ["ITP AP-COE (Produzione)", record.itp_ap_coe],
        ["ITP AP-COE Resp", record.itp_ap_coe_resp],
        ["ITP AP-COE TEAM", record.itp_ap_coe_team],
        ["ITP AP-COE TEAM Resp", record.itp_ap_coe_team_resp],
        ["Responsabile Applicativo", record.responsabile_applicativo],
      ],
    },
    {
      title: "Pianificazione, Migrazione & Dismissione",
      fields: [
        ["Wave (Month)", record.month],
        ["Migration Date", record.migration_date],
        ["Replan Date", record.replan_date],
        ["DRY RUN", record.dry_run],
        ["Status Activity", record.status_activity],
        ["Change Produzione", record.change_produzione],
        ["Confermata", record.confermata],
        ["Richiesta dismissione", record.richiesta_dismissione],
        ["Status dismissione", record.status_dismissione],
        ["Email mandata", record.email_mandata],
        ["Richiesta flussi", record.richiesta_flussi],
        ["Apertura flussi", record.apertura_flussi],
        ["CFT", record.cft],
      ],
    },
  ];

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <div className="drawer" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
          <div>
            <div className="cell-muted">{record.record_id} · {record.refi_code}</div>
            <h2 style={{ margin: "4px 0 8px", fontSize: 18 }}>
              {record.source_instance} — {record.application}
            </h2>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              <EnvBadge env={record.ambiente} />
              <ScopeBadge scope={record.scope_category} />
              <RoleBadge role={record.instance_role} />
              <ActivityBadge status={record.status_activity} />
            </div>
          </div>
          <button className="btn" onClick={onClose} aria-label="Chiudi dettaglio">
            <X size={16} />
          </button>
        </div>

        <div className="drawer-section">
          <h4>Notes</h4>
          <div style={{ background: "var(--surface-alt)", padding: 10, borderRadius: 8, fontSize: 13 }}>
            {record.notes || "Nessuna nota"}
          </div>
        </div>

        {sections.map((sec) => (
          <div className="drawer-section" key={sec.title}>
            <h4>{sec.title}</h4>
            <div className="kv-grid">
              {sec.fields.map(([label, val]) => (
                <div key={label}>
                  <div className="kv-label">{label}</div>
                  <div className="kv-val">{val || "—"}</div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function GovernanceView() {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [ambiente, setAmbiente] = useState("");
  const [itpCoe, setItpCoe] = useState("");
  const [itpTeam, setItpTeam] = useState("");
  const [tribe, setTribe] = useState("");
  const [month, setMonth] = useState("");
  const [statusAct, setStatusAct] = useState("");
  const [scope, setScope] = useState("");
  const [role, setRole] = useState("");
  const [sharedOnly, setSharedOnly] = useState(false);
  const [sortBy, setSortBy] = useState("record_id");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState<GovernanceRecord | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedSearch(searchInput);
      setOffset(0);
    }, 280);
    return () => clearTimeout(t);
  }, [searchInput]);

  const { data: opts } = useFilterOptions();
  const { data, isLoading, isError, error } = useGovernanceList({
    search: debouncedSearch,
    ambiente,
    itp_ap_coe: itpCoe,
    itp_ap_coe_team: itpTeam,
    tribe_unit_coe: tribe,
    month,
    status_activity: statusAct,
    scope_category: scope,
    instance_role: role,
    shared_only: sharedOnly,
    sort_by: sortBy,
    sort_dir: sortDir,
    limit: PAGE_SIZE,
    offset,
  });

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(col);
      setSortDir("asc");
    }
    setOffset(0);
  };

  const resetFilters = () => {
    setSearchInput("");
    setDebouncedSearch("");
    setAmbiente("");
    setItpCoe("");
    setItpTeam("");
    setTribe("");
    setMonth("");
    setStatusAct("");
    setScope("");
    setRole("");
    setSharedOnly(false);
    setOffset(0);
  };

  return (
    <div>
      <div className="filter-bar">
        <div style={{ position: "relative", minWidth: 230, flex: "1 1 230px" }}>
          <Search
            size={15}
            style={{ position: "absolute", left: 10, top: 10, color: "var(--text-muted)" }}
          />
          <input
            className="input"
            style={{ width: "100%", paddingLeft: 32 }}
            placeholder="Cerca SID, App, REFI, Notes, Host..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
          />
        </div>

        <select className="select" value={ambiente} onChange={(e) => { setAmbiente(e.target.value); setOffset(0); }}>
          <option value="">Tutti gli Ambienti</option>
          {opts?.ambienti.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>

        <select className="select" value={scope} onChange={(e) => { setScope(e.target.value); setOffset(0); }}>
          <option value="">Tutti gli Scope</option>
          <option value="IN_SCOPE">In Scope ExaCC</option>
          <option value="PRE_OBSO">PRE OBSO</option>
          <option value="SECRET">Secret</option>
          <option value="UNUSED">Unused</option>
        </select>

        <select className="select" value={role} onChange={(e) => { setRole(e.target.value); setOffset(0); }}>
          <option value="">Tutti i Ruoli</option>
          <option value="PRIMARY">Primaria</option>
          <option value="SECONDARY">Secondaria</option>
        </select>

        <select className="select" value={itpCoe} onChange={(e) => { setItpCoe(e.target.value); setOffset(0); }}>
          <option value="">Tutti ITP AP-COE</option>
          {opts?.itp_ap_coes.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>

        <select className="select" value={itpTeam} onChange={(e) => { setItpTeam(e.target.value); setOffset(0); }}>
          <option value="">Tutti ITP Team</option>
          {opts?.itp_ap_coe_teams.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>

        <select className="select" value={tribe} onChange={(e) => { setTribe(e.target.value); setOffset(0); }}>
          <option value="">Tutte le Tribe</option>
          {opts?.tribe_unit_coes.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>

        <select className="select" value={month} onChange={(e) => { setMonth(e.target.value); setOffset(0); }}>
          <option value="">Tutte le Wave (Month)</option>
          {opts?.months.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>

        <select className="select" value={statusAct} onChange={(e) => { setStatusAct(e.target.value); setOffset(0); }}>
          <option value="">Tutti Status Activity</option>
          {opts?.status_activities.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>

        <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 13, cursor: "pointer" }}>
          <input
            type="checkbox"
            checked={sharedOnly}
            onChange={(e) => { setSharedOnly(e.target.checked); setOffset(0); }}
          />
          Solo condivise
        </label>

        <button className="btn" onClick={resetFilters}>
          <RotateCcw size={14} /> Reset
        </button>
      </div>

      {isError && (
        <div className="alert-box alert-error">
          Errore nel caricamento Governance: {error instanceof Error ? error.message : "Errore sconosciuto"}
        </div>
      )}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th className="sortable" onClick={() => toggleSort("record_id")}>
                ID <ArrowUpDown size={11} />
              </th>
              <th className="sortable" onClick={() => toggleSort("source_instance")}>
                Source Istance <ArrowUpDown size={11} />
              </th>
              <th className="sortable" onClick={() => toggleSort("application")}>
                Application / REFI <ArrowUpDown size={11} />
              </th>
              <th className="sortable" onClick={() => toggleSort("ambiente")}>
                Env <ArrowUpDown size={11} />
              </th>
              <th className="sortable" onClick={() => toggleSort("scope_category")}>
                Scope & Ruolo <ArrowUpDown size={11} />
              </th>
              <th className="sortable" onClick={() => toggleSort("itp_ap_coe")}>
                ITP AP-COE / Team <ArrowUpDown size={11} />
              </th>
              <th className="sortable" onClick={() => toggleSort("tribe_unit_coe")}>
                Tribe Owner <ArrowUpDown size={11} />
              </th>
              <th className="sortable" onClick={() => toggleSort("migration_date")}>
                Wave / Migration Date <ArrowUpDown size={11} />
              </th>
              <th className="sortable" onClick={() => toggleSort("status_activity")}>
                Migrazione / Dismissione <ArrowUpDown size={11} />
              </th>
            </tr>
          </thead>
          <tbody>
            {isLoading && !data ? (
              <tr>
                <td colSpan={9} className="empty-state">Caricamento istanze...</td>
              </tr>
            ) : !data || data.items.length === 0 ? (
              <tr>
                <td colSpan={9} className="empty-state">Nessun record corrisponde ai filtri selezionati.</td>
              </tr>
            ) : (
              data.items.map((r) => (
                <tr key={r.record_id} className="clickable" onClick={() => setSelected(r)}>
                  <td className="cell-mono">{r.record_id}</td>
                  <td>
                    <div className="cell-mono" style={{ fontWeight: 600 }}>{r.source_instance || "—"}</div>
                    <div className="cell-muted">{r.source_hostname || "—"}</div>
                    {r.is_shared_instance && (
                      <span className="badge badge-purple" style={{ marginTop: 4 }}>
                        <Share2 size={10} /> Condivisa ({r.shared_app_count} app)
                      </span>
                    )}
                  </td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{r.application || "—"}</div>
                    <div className="cell-muted">{r.refi_code} · {r.nome_sigla_servizio || "—"}</div>
                  </td>
                  <td><EnvBadge env={r.ambiente} /></td>
                  <td>
                    <div style={{ display: "flex", flexDirection: "column", gap: 4, alignItems: "flex-start" }}>
                      <ScopeBadge scope={r.scope_category} />
                      <RoleBadge role={r.instance_role} />
                    </div>
                  </td>
                  <td>
                    <div>{r.itp_ap_coe || "—"}</div>
                    <div className="cell-muted">{r.itp_ap_coe_team || "—"}</div>
                  </td>
                  <td>
                    <div>{r.tribe_unit_coe || "—"}</div>
                    <div className="cell-muted">{r.tribe_unit_coe_resp || "—"}</div>
                  </td>
                  <td>
                    <div className="cell-mono">
                      {r.migration_date ? r.migration_date : <span className="cell-muted">Data TBD</span>}
                    </div>
                    {r.replan_date && (
                      <div className="cell-diff" style={{ marginTop: 3, display: "inline-block" }}>
                        Replan: {r.replan_date}
                      </div>
                    )}
                    <div className="cell-muted">Wave: {r.month || "—"}</div>
                  </td>
                  <td>
                    <ActivityBadge status={r.status_activity} />
                    <div className="cell-muted" style={{ marginTop: 4 }}>
                      Dism.: {r.status_dismissione || "—"}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>

        {data && (
          <div className="pagination">
            <span>
              Mostrati {data.items.length} di {data.total} record (clicca una riga per tutti i 38 campi)
            </span>
            <div style={{ display: "flex", gap: 8 }}>
              <button
                className="btn"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
              >
                Precedente
              </button>
              <button
                className="btn"
                disabled={offset + PAGE_SIZE >= data.total}
                onClick={() => setOffset(offset + PAGE_SIZE)}
              >
                Successiva
              </button>
            </div>
          </div>
        )}
      </div>

      {selected && <DetailDrawer record={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}
