#!/usr/bin/env bash
set -Eeuo pipefail

: "${PORT:=10000}"

if [[ ! "$PORT" =~ ^[0-9]+$ ]]; then
    echo "Invalid PORT value." >&2
    exit 1
fi

export PORT

envsubst '${PORT}' \
    < /etc/nginx/render-nginx.conf.template \
    > /etc/nginx/conf.d/default.conf

nginx -t

runuser -u appuser -- uvicorn demo_app.main:app \
    --app-dir /app \
    --host 127.0.0.1 \
    --port 8000 \
    --workers 1 \
    --proxy-headers \
    --forwarded-allow-ips=127.0.0.1 &

BACKEND_PID=$!

nginx -g 'daemon off;' &
NGINX_PID=$!

cleanup() {
    kill "$BACKEND_PID" "$NGINX_PID" 2>/dev/null || true
    wait "$BACKEND_PID" 2>/dev/null || true
    wait "$NGINX_PID" 2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

set +e
wait -n "$BACKEND_PID" "$NGINX_PID"
STATUS=$?
set -e

echo "A required service process exited (status: $STATUS)." >&2
exit 1