# --- Build Stage ---
FROM python:3.12-slim AS builder
WORKDIR /app
COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir --prefix=/install .

# --- Runtime Stage (Non-Root, Port 8000) ---
FROM python:3.12-slim AS runtime
WORKDIR /app
RUN groupadd -r -g 1000 appuser && useradd -r -u 1000 -g appuser appuser
COPY --from=builder /install /usr/local
COPY app ./app
RUN mkdir -p /tmp/exacc_gov_snapshots /data && chown -R appuser:appuser /app /tmp/exacc_gov_snapshots /data
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
