---
name: react-frontend
description: >-
  Build, structure, and maintain the React + TypeScript + Vite cloud frontend
  component in `frontend/`. Use this skill when scaffolding the frontend,
  building data tables/filters/dashboards backed by the FastAPI Excel APIs,
  integrating typed API clients, or configuring frontend runtime environment
  variables and builds.
---

# React Frontend Component Skill

Use this skill for all work inside the `frontend/` cloud component.

## Target Stack & Architecture

- **Framework & Build**: React + TypeScript (`strict: true`) + Vite.
- **Server State & Caching**: `@tanstack/react-query` for API calls, caching,
  loading/error states, and automatic invalidation after a dataset reload.
- **Tabular Data**: `@tanstack/react-table` for server-side (preferred for large
  Excel sheets) or client-side sorting, filtering, and pagination.
- **API Contract**: Keep request/response TypeScript types synchronized with the
  FastAPI OpenAPI schema (`openapi.json` -> generated types or mirrored DTOs in
  `src/api/types.ts`). Never duplicate untyped `fetch` calls across components.
- **Runtime Configuration (Cloud-Agnostic)**: Never hardcode backend URLs. Read
  from a runtime config helper (`src/config.ts`) that checks `window.__APP_CONFIG__`
  (injected at container startup) first and falls back to `import.meta.env.VITE_API_BASE_URL`
  for local Vite dev.

See [references/project-structure.md](./references/project-structure.md) for the
recommended folder layout, API client pattern, and runtime config template.

## Workflow Steps

1. **Inspect API Contract First**: Before creating or updating a UI view, inspect
   the corresponding FastAPI route and Pydantic response schema in `backend/`
   (or `openapi.json`) so pagination, filter query params, and nullable fields
   match exactly.
2. **Isolate Data Access**: Put all HTTP calls in `src/api/` and React Query
   hooks in `src/hooks/`. Components must consume typed hooks, not raw `fetch`.
3. **Handle Excel Dataset Metadata & Reloads**:
   - Surface dataset status (`last_loaded_at`, `source_version`, row counts) via
     the backend metadata/health endpoint so users know how fresh the data is.
   - If the UI triggers a periodic upload or reload endpoint, invalidate all
     relevant React Query keys upon success and show explicit validation errors
     returned by the backend if an uploaded Excel file is rejected.
4. **Design Resilient Tabular Views**:
   - Always handle `loading`, `error`, `empty`, and `stale/reloading` states.
   - Format dates, currency, and nullable Excel cells explicitly (never render
     raw `NaN`, `null`, or unformatted ISO strings in table cells).
   - Debounce search inputs (250–350 ms) before firing filter queries.
5. **Verify Before Finishing**:
   Run all available checks in `frontend/`:
   ```bash
   cd frontend && npm run typecheck && npm run lint && npm test -- --run && npm run build
   ```
   (Adjust script names to match `frontend/package.json`.)
