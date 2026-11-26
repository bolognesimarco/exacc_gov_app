---
name: cloud-docker-deployment
description: >-
  Containerize, wire together, and prepare cloud-agnostic deployment for the 2
  independent components (`frontend` and `backend`) using Docker and Docker
  Compose. Use this skill when writing Dockerfiles, Nginx configs,
  docker-compose.yml, environment templates, healthchecks, or CI/CD container
  build pipelines.
---

# Cloud-Agnostic Docker Deployment Skill (2 Components)

Use this skill whenever creating or modifying containerization, local
orchestration, or cloud deployment manifests for the two independent components:

1. **Component 1 — `frontend`**: Static React/Vite bundle served by unprivileged
   Nginx with runtime environment injection (`config.js`).
2. **Component 2 — `backend`**: Python/FastAPI service reading the 2 Excel files
   from a mounted volume or external storage source.

See [references/docker-templates.md](./references/docker-templates.md) for
production-ready multi-stage `Dockerfile`s, `nginx.conf`, and `docker-compose.yml`.

## Mandatory Cloud-Agnostic Rules (12-Factor)

1. **Two Independent Images**: Always maintain separate `frontend/Dockerfile`
   and `backend/Dockerfile` so each component can scale, deploy, and roll back
   independently on any container platform (Kubernetes, Cloud Run, AWS ECS,
   Azure Container Apps, OCI Container Instances).
2. **Build Once, Run Anywhere**:
   - Never bake environment-specific URLs, secrets, or Excel data files into
     either Docker image.
   - Inject `API_BASE_URL` into the frontend at container startup via an
     entrypoint script writing `/usr/share/nginx/html/config.js`.
   - Pass all backend settings via environment variables (`EXCEL_1_PATH`,
     `EXCEL_2_PATH`, `CORS_ALLOW_ORIGINS`, `ADMIN_API_KEY`, `LOG_LEVEL`).
3. **Non-Root & Minimal Footprint**:
   - Use multi-stage builds and slim/alpine bases.
   - Run both containers as non-root users (`nginxinc/nginx-unprivileged` on port
     `8080` for frontend; dedicated `appuser` on port `8000` for backend).
   - Provide `.dockerignore` in both `frontend/` and `backend/` (excluding
     `node_modules`, `.venv`, `__pycache__`, `.git`, local `.env`, and real data).
4. **Health Probes & Graceful Shutdown**:
   - Frontend: `GET /healthz` returning `200 ok`.
   - Backend: `GET /health/live` (liveness) and `GET /health/ready` (readiness).
   - Use `exec` form (`CMD ["uvicorn", ...]`) so `SIGTERM` reaches the process
     directly.
5. **Multi-Replica / Multi-Worker Consistency Note**:
   - Run **1 Uvicorn worker per container** (`--workers 1`) when storing the
     active Excel snapshot in process memory, and scale horizontally via cloud
     replicas—or use a shared read-only snapshot store/object storage trigger so
     reloads never leave stale workers behind.
6. **Secrets & Sample Data**:
   - Commit `.env.example` documenting all required env vars. Never commit real
     secrets or confidential production `.xlsx` files to Git.

## Verification Steps

Run from the repository root after editing Docker or Compose configs:

```bash
docker compose config
docker compose build
docker compose up -d
curl -sf http://localhost:8000/health/live
curl -sf http://localhost:8000/health/ready
curl -sf http://localhost:8080/healthz
docker compose down
```

Verify non-root execution inside built images (`docker run --rm <image> id`).
