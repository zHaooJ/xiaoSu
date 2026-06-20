#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/apps/api"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$ROOT_DIR/.uv-cache}"
export LLM_PROVIDER="${LLM_PROVIDER:-mock}"
export AGENT_PLANNER="${AGENT_PLANNER:-mock}"

uv run python "$ROOT_DIR/scripts/eval_agent.py" "$@"
