#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${LOG_DIR:-$ROOT_DIR/logs}"
mkdir -p "$LOG_DIR"

API_LOG="$LOG_DIR/api.stdout.log"
WEB_LOG="$LOG_DIR/web.stdout.log"
PID_FILE="$LOG_DIR/start.pid"
WEB_ORIGIN="http://127.0.0.1:${WEB_PORT:-3020}"
export CORS_ORIGINS="${CORS_ORIGINS:-$WEB_ORIGIN,http://localhost:${WEB_PORT:-3020}}"

cd "$ROOT_DIR"

echo "Starting Xiaosu API and Web..."
echo "Logs:"
echo "  API: $API_LOG"
echo "  Web: $WEB_LOG"

"$ROOT_DIR/scripts/start_api.sh" >"$API_LOG" 2>&1 &
API_PID=$!
WEB_PID=""

cleanup() {
  echo
  echo "Stopping Xiaosu services..."
  if [ -n "${API_PID:-}" ]; then
    kill "$API_PID" >/dev/null 2>&1 || true
    wait "$API_PID" >/dev/null 2>&1 || true
  fi
  if [ -n "${WEB_PID:-}" ]; then
    kill "$WEB_PID" >/dev/null 2>&1 || true
    wait "$WEB_PID" >/dev/null 2>&1 || true
  fi
}
trap cleanup INT TERM EXIT

sleep 2
if ! kill -0 "$API_PID" >/dev/null 2>&1; then
  echo "API failed to start. Recent log:"
  tail -40 "$API_LOG" || true
  exit 1
fi

"$ROOT_DIR/scripts/start_web_prod.sh" >"$WEB_LOG" 2>&1 &
WEB_PID=$!
echo "$API_PID $WEB_PID" >"$PID_FILE"

sleep 2
if ! kill -0 "$WEB_PID" >/dev/null 2>&1; then
  echo "Web failed to start. Recent log:"
  tail -40 "$WEB_LOG" || true
  exit 1
fi

echo "Xiaosu is running:"
echo "  API: http://${API_HOST:-127.0.0.1}:${API_PORT:-8020}"
echo "  Web: http://127.0.0.1:${WEB_PORT:-3020}"
echo "Press Ctrl+C to stop."

wait "$API_PID" "$WEB_PID"
