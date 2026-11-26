# React Frontend Reference Structure

## Recommended Directory Layout

```text
frontend/
├── public/
│   └── config.js              # Overwritten at container start for cloud-agnostic env injection
├── src/
│   ├── api/
│   │   ├── client.ts          # Base fetch wrapper (base URL, error normalization, auth headers)
│   │   ├── types.ts           # Typed DTOs synced with FastAPI OpenAPI schema
│   │   └── datasets.ts        # Endpoint functions (queries, metadata, reload/upload)
│   ├── components/            # Reusable UI primitives (DataTable, FilterBar, StatusBadge)
│   ├── features/              # Domain screens / views
│   ├── hooks/                 # TanStack Query hooks wrapping src/api/*
│   ├── config.ts              # Runtime config resolver (window.__APP_CONFIG__ -> import.meta.env)
│   ├── App.tsx
│   └── main.tsx
├── Dockerfile
├── nginx.conf
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## Runtime Config Helper (`src/config.ts`)

Enables building **one** immutable Docker image and deploying it to dev/staging/prod
on any cloud provider without rebuilding Vite:

```ts
declare global {
  interface Window {
    __APP_CONFIG__?: {
      API_BASE_URL?: string;
    };
  }
}

export const APP_CONFIG = {
  apiBaseUrl:
    window.__APP_CONFIG__?.API_BASE_URL ??
    import.meta.env.VITE_API_BASE_URL ??
    "/api/v1",
};
```

In `index.html`, load `<script src="/config.js"></script>` before the main module.
In development, `public/config.js` can simply be `window.__APP_CONFIG__ = {};`.

## API Client & Error Handling Pattern

- Normalize FastAPI HTTP errors (`detail` string or structured validation object)
  into a typed `ApiError` class so UI components can display actionable messages.
- Support `AbortSignal` from TanStack Query (`queryFn: ({ signal }) => ...`) to
  cancel stale requests when users change table filters rapidly.
- Configure `vite.config.ts` with a dev proxy (`/api -> http://localhost:8000`)
  to mirror production reverse-proxy routing and simplify local CORS.
