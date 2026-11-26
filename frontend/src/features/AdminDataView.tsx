import { useState, type FormEvent } from "react";
import { CheckCircle2, Database, RefreshCw, ShieldCheck, Upload } from "lucide-react";
import { ApiError } from "../api/client";
import { useMetadata, useReloadWorkbooks, useUploadWorkbooks } from "../hooks/useDatasets";

export function AdminDataView() {
  const { data: meta, isLoading } = useMetadata();
  const reloadMut = useReloadWorkbooks();
  const uploadMut = useUploadWorkbooks();

  const [apiKey, setApiKey] = useState("dev-local-key");
  const [govFile, setGovFile] = useState<File | null>(null);
  const [invFile, setInvFile] = useState<File | null>(null);

  const handleUpload = (e: FormEvent) => {
    e.preventDefault();
    if (!govFile && !invFile) return;
    uploadMut.mutate({ apiKey, govFile, invFile });
  };

  const activeError = reloadMut.error || uploadMut.error;
  const activeSuccess = uploadMut.data || reloadMut.data;

  return (
    <div style={{ maxWidth: 900 }}>
      {/* Active Snapshot Card */}
      <div className="card" style={{ marginBottom: 20 }}>
        <h3 className="card-title">
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <Database size={16} /> Snapshot SQLite Attivo (Sola Lettura)
          </span>
          {meta && <span className="badge badge-success">Attivo · v{meta.dataset_version}</span>}
        </h3>

        {isLoading || !meta ? (
          <div className="cell-muted">Caricamento metadati...</div>
        ) : (
          <div className="kv-grid">
            <div>
              <div className="kv-label">Excel 1 (Governance)</div>
              <div className="kv-val cell-mono">
                {meta.governance_file} ({meta.governance_rows} righe)
              </div>
            </div>
            <div>
              <div className="kv-label">Excel 2 (Prenotazioni Primarie)</div>
              <div className="kv-val cell-mono">
                {meta.inventory_file} ({meta.inventory_rows} righe)
              </div>
            </div>
            <div>
              <div className="kv-label">Ultimo Caricamento (UTC)</div>
              <div className="kv-val cell-mono">{new Date(meta.loaded_at).toLocaleString("it-IT")}</div>
            </div>
            <div>
              <div className="kv-label">Avvisi Parsing</div>
              <div className="kv-val">{meta.warnings.length}</div>
            </div>
          </div>
        )}
      </div>

      {/* Feedback banners */}
      {activeSuccess && (
        <div className="alert-box alert-success" style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <CheckCircle2 size={16} />
          <span>
            Aggiornamento completato ({activeSuccess.status}). Nuovo snapshot{" "}
            <strong>v{activeSuccess.metadata.dataset_version}</strong> — Governance:{" "}
            {activeSuccess.metadata.governance_rows} righe, Prenotazioni:{" "}
            {activeSuccess.metadata.inventory_rows} righe.
          </span>
        </div>
      )}

      {activeError && (
        <div className="alert-box alert-error">
          <strong>Operazione rifiutata (lo snapshot precedente rimane attivo):</strong>{" "}
          {activeError instanceof Error ? activeError.message : "Errore sconosciuto"}
          {activeError instanceof ApiError && activeError.errors.length > 0 && (
            <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
              {activeError.errors.map((err, i) => (
                <li key={i}>{err}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Admin Key & Actions */}
      <div className="card" style={{ marginBottom: 20 }}>
        <h3 className="card-title">
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <ShieldCheck size={16} /> Autenticazione Admin & Reload da Volume
          </span>
        </h3>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "flex-end" }}>
          <div style={{ flex: "1 1 280px" }}>
            <label className="kv-label" style={{ display: "block", marginBottom: 4 }}>
              Header X-Admin-Api-Key
            </label>
            <input
              type="password"
              className="input"
              style={{ width: "100%" }}
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="Inserisci ADMIN_API_KEY"
            />
          </div>

          <button
            className="btn btn-primary"
            disabled={reloadMut.isPending || !apiKey}
            onClick={() => {
              uploadMut.reset();
              reloadMut.mutate(apiKey);
            }}
          >
            <RefreshCw size={15} />
            {reloadMut.isPending ? "Ricaricamento..." : "Ricarica Excel da Disco"}
          </button>
        </div>
      </div>

      {/* Upload Form */}
      <form className="card" onSubmit={handleUpload}>
        <h3 className="card-title">
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <Upload size={16} /> Upload Nuove Versioni Excel (.xlsx)
          </span>
        </h3>
        <p className="cell-muted" style={{ marginTop: 0 }}>
          Puoi caricare uno o entrambi i file Excel. Il backend valida intestazioni e struttura prima di
          effettuare lo swap atomico: in caso di errori i dati attuali non vengono mai interrotti.
        </p>

        <div className="kv-grid" style={{ marginBottom: 16 }}>
          <div>
            <label className="kv-label" style={{ display: "block", marginBottom: 6 }}>
              Excel 1 — Governance (.xlsx)
            </label>
            <input
              type="file"
              accept=".xlsx"
              onChange={(e) => setGovFile(e.target.files?.[0] ?? null)}
            />
          </div>

          <div>
            <label className="kv-label" style={{ display: "block", marginBottom: 6 }}>
              Excel 2 — Prenotazioni Primarie (.xlsx)
            </label>
            <input
              type="file"
              accept=".xlsx"
              onChange={(e) => setInvFile(e.target.files?.[0] ?? null)}
            />
          </div>
        </div>

        <button
          type="submit"
          className="btn btn-primary"
          disabled={uploadMut.isPending || !apiKey || (!govFile && !invFile)}
        >
          <Upload size={15} />
          {uploadMut.isPending ? "Validazione & Swap..." : "Valida e Carica Nuovi Excel"}
        </button>
      </form>
    </div>
  );
}
