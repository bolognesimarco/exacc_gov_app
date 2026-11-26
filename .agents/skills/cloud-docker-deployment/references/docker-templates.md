# Cloud-Agnostic Docker Reference Templates

## 1. Frontend Component (`frontend/Dockerfile`)

```dockerfile
# --- Build Stage ---
FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# --- Runtime Stage (Non-Root, Port 8080) ---
FROM nginxinc/nginx-unprivileged:1.27-alpine AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
COPY docker-entrypoint.d/40-runtime-config.sh /docker-entrypoint.d/40-runtime-config.sh
USER root
RUN chmod +x /docker-entrypoint.d/40-runtime-config.sh \
    && chown nginx:nginx /usr/share/nginx/html/config.js || true
USER 101
EXPOSE 8080
```

### Runtime Config Script (`frontend/docker-entrypoint.d/40-runtime-config.sh`)

```sh
#!/bin/sh
set -eu
cat <<EOF > /usr/share/nginx/html/config.js
window.__APP_CONFIG__ = {
  API_BASE_URL: "${API_BASE_URL:-/api/v1}"
};
EOF
```

### SPA Nginx Config (`frontend/nginx.conf`)

```nginx
server {
    listen 8080;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;

    location = /healthz {
        access_log off;
        add_header Content-Type text/plain;
        return 200 "ok\n";
    }

    location = /config.js {
        add_header Cache-Control "no-store";
    }

    location /assets/ {
        add_header Cache-Control "public, max-age=31536000, immutable";
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

---

## 2. Backend Component (`backend/Dockerfile`)

```dockerfile
FROM python:3.12-slim AS builder
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock* ./
RUN uv pip install --system --no-cache .

FROM python:3.12-slim AS runtime
WORKDIR /app
RUN groupadd -r appuser && useradd -r -g appuser appuser
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY app ./app
RUN mkdir -p /tmp/excel_snapshots && chown -R appuser:appuser /app /tmp/excel_snapshots
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```

---

## 3. Local Integration (`docker-compose.yml`)

```yaml
services:
  backend:
    build:
      context: ./backend
    ports:
      - "8000:8000"
    environment:
      EXCEL_1_PATH: /data/workbook1.xlsx
      EXCEL_2_PATH: /data/workbook2.xlsx
      CORS_ALLOW_ORIGINS: http://localhost:8080,http://localhost:5173
      ADMIN_API_KEY: dev-local-key
    volumes:
      - ./data:/data:ro
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready')"]
      interval: 15s
      timeout: 5s
      retries: 3

  frontend:
    build:
      context: ./frontend
    ports:
      - "8080:8080"
    environment:
      API_BASE_URL: http://localhost:8000/api/v1
    depends_on:
      backend:
        condition: service_healthy
```
