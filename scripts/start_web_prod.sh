#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/apps/web"
WEB_PORT="${WEB_PORT:-3020}"

if command -v pnpm >/dev/null 2>&1; then
  WEB_PORT="$WEB_PORT" npm_config_store_dir="$ROOT_DIR/.pnpm-store" pnpm start
elif command -v corepack >/dev/null 2>&1; then
  WEB_PORT="$WEB_PORT" COREPACK_HOME="${COREPACK_HOME:-$ROOT_DIR/.corepack}" npm_config_store_dir="$ROOT_DIR/.pnpm-store" corepack pnpm start
else
  echo "pnpm or corepack is required. Install pnpm before starting the web app." >&2
  exit 1
fi
