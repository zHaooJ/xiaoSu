#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/apps/api"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$ROOT_DIR/.uv-cache}"

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is required. Install uv before starting the API." >&2
  exit 1
fi

uv run uvicorn xiaosu_api.main:app --host "${API_HOST:-127.0.0.1}" --port "${API_PORT:-8020}"
