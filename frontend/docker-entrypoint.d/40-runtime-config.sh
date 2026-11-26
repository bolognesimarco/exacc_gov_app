#!/bin/sh
set -eu
cat <<EOF > /usr/share/nginx/html/config.js
window.__APP_CONFIG__ = {
  API_BASE_URL: "${API_BASE_URL:-/api/v1}"
};
EOF
