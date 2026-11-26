# --- Build Stage ---
FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi
COPY . .
RUN npm run build

# --- Runtime Stage (Non-Root Nginx, Port 8080) ---
FROM nginxinc/nginx-unprivileged:1.27-alpine AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
COPY docker-entrypoint.d/40-runtime-config.sh /docker-entrypoint.d/40-runtime-config.sh
USER root
RUN chmod +x /docker-entrypoint.d/40-runtime-config.sh \
    && touch /usr/share/nginx/html/config.js \
    && chown 101:101 /usr/share/nginx/html/config.js
USER 101
EXPOSE 8080
