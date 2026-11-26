# Project Status (`exacc_gov_app`)

Ultimo aggiornamento: **2026-11-26**

## Stato Attuale: MVP Completo Implementato

Entrambi i componenti cloud sono implementati, containerizzati e pronti per l'avvio locale o il deploy su qualsiasi piattaforma container.

### 1. Backend (`backend/` — Python 3.12+ / FastAPI / SQLite Read-Only)
- **Snapshot Engine** (`backend/app/data/`):
  - Parsing dei 2 `.xlsx` con `openpyxl(read_only=True, data_only=True)`, preservazione zeri iniziali, materializzazione in snapshot SQLite immutabile (`mode=ro`) con **swap atomico blue/green**.
  - Classificazione automatica da `Notes` (`PRE_OBSO`, `SECRET`, `UNUSED`, `IN_SCOPE`; ruolo `PRIMARY` / `SECONDARY` + estrazione `linked_primary_sid`) e calcolo istanze condivise tra più applicazioni.
- **API v1** (`backend/app/api/v1/`):
  - `GET /health/live`, `GET /health/ready` (`503` se snapshot non pronto), `GET /api/v1/metadata`
  - `GET /api/v1/dashboard/kpis`
  - `GET /api/v1/governance`, `GET /api/v1/governance/filters`, `GET /api/v1/governance/{record_id}`
  - `GET /api/v1/reconciliation` (`ALIGNED`, `MISMATCH`, `MISSING_BOOKING`, `OUT_OF_SCOPE_BOOKED`, `ORPHAN_BOOKING`, `NOT_APPLICABLE`)
  - `GET /api/v1/lifecycle` (secondarie con stato primaria collegata, `Unused`, istanze condivise/disassociazioni)
  - `POST /api/v1/admin/reload` e `POST /api/v1/admin/upload` (protetti da `X-Admin-Api-Key`, con rollback atomico in caso di errori di validazione).
- **Test & Qualità**: 13 test `pytest`, `ruff check`, `mypy` tutti verdi.

### 2. Frontend (`frontend/` — React + TypeScript + Vite + TanStack Query)
- **5 viste complete**:
  1. `Dashboard KPI` (avanzamento primarie, scope, conciliazione, breakdown Ambiente / Wave / ITP AP-COE / TRIBE-UNIT-COE)
  2. `Governance Istanze` (ricerca debounced, filtri multipli, ordinamento, paginazione, drawer dettaglio con tutti i 38 campi)
  3. `Conciliazione Excel 1 vs Excel 2` (tab per stato + confronto affiancato con evidenziazione mismatch data/cluster)
  4. `Secondarie & Dismissioni` (idoneità dismissione secondarie vs stato primaria, `Unused`, istanze condivise & disassociazioni)
  5. `Reload / Upload Excel` (stato snapshot, reload da disco, upload nuovi `.xlsx` con validazione)
- **Configurazione runtime cloud-agnostic**: `public/config.js` sovrascritto all'avvio del container Nginx da `API_BASE_URL`.

### 3. Containerizzazione (`docker-compose.yml`, `.env.example`)
- `backend/Dockerfile` (multi-stage `python:3.12-slim`, non-root `appuser`, porta `8000`, 1 worker).
- `frontend/Dockerfile` (multi-stage `node:22-alpine` -> `nginxinc/nginx-unprivileged:1.27-alpine`, non-root uid `101`, porta `8080`, `/healthz`).

## Come Avviare in Locale

```bash
docker compose up --build
```
- Frontend: `http://localhost:8080`
- Backend API & Swagger: `http://localhost:8000/docs`
