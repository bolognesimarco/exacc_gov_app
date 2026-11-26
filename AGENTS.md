# Project Architecture & Agent Rules (`exacc_gov_app`)

This repository contains a **cloud-agnostic, two-component web application** backed by **2 read-only Excel (`.xlsx`) workbooks** queried as a relational database with periodic reload/upload support.

## Repository Layout

- `frontend/` — Cloud Component 1: React + TypeScript + Vite SPA served via unprivileged Nginx.
- `backend/` — Cloud Component 2: Python 3.12+ + FastAPI REST API with an embedded read-only SQL snapshot engine over the 2 Excel workbooks.
- `data/` — Local/sample Excel fixtures for development only (never commit confidential production Excel files or secrets).
- `docker-compose.yml` — Local multi-container orchestration wiring both components.

## Workspace Skills (Always Consult Before Editing)

Before working on a component, load the matching skill from `.agents/skills/`:

- Frontend (`frontend/`) -> `react-frontend`
- Backend API (`backend/app/api`, `schemas`, `services`) -> `python-fastapi-backend`
- Excel parsing, schema validation, joins, snapshots (`backend/app/data`) -> `excel-as-database`
- Dockerfiles, Nginx, Compose, cloud runtime config -> `cloud-docker-deployment`

## Cross-Component Invariants

1. **Strict Component Isolation**: Keep `frontend/` and `backend/` independently buildable and deployable as separate Docker containers; communicate exclusively over versioned HTTP JSON APIs (`/api/v1/...`).
2. **Contract First**: Any API route or Pydantic response schema change in `backend/` must stay synchronized with TypeScript DTOs in `frontend/src/api/types.ts`.
3. **Never Parse Excel Per Request**: Load both `.xlsx` files into an immutable read-only SQLite/DuckDB snapshot and use atomic swap on reload/upload so failed reloads never break active traffic.
4. **12-Factor Portability**: No hardcoded URLs, credentials, or cloud-provider lock-in inside application code or Docker images; configure everything via environment variables.
