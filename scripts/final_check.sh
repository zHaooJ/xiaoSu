#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "== Project structure =="
./scripts/check.sh

echo "== Backend tests =="
./scripts/test_api.sh

echo "== Agent evals =="
./scripts/eval_agent.sh

echo "== Sensitive file scan =="
if [ -f "$ROOT_DIR/.env" ]; then
  echo "Local .env exists and is ignored by git. Do not commit it."
fi

if find "$ROOT_DIR" -maxdepth 3 \( -name "*.key" -o -name "*.pem" \) | grep -q .; then
  echo "Sensitive-looking files found." >&2
  find "$ROOT_DIR" -maxdepth 3 \( -name "*.key" -o -name "*.pem" \) >&2
  exit 1
fi

echo "== Runtime data =="
find "$ROOT_DIR/data" -maxdepth 2 -type f -printf "%P\n"

echo "Final check passed."
