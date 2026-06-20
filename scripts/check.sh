#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

test -f ".env.example"
test -f ".gitignore"
test -f "README.md"
test -d "apps/api/src/xiaosu_api"
test -d "apps/web/app"
test -d "scripts"
test -d "logs"
test -d "data/uploads"
test -d "data/vectorstore"

if [ -f ".env" ]; then
  echo "Local .env exists. This is fine locally, but it must not be committed."
fi

find apps scripts \
  -path "*/.venv/*" -prune -o \
  -path "*/.pytest_cache/*" -prune -o \
  -path "*/.next/*" -prune -o \
  -path "*/node_modules/*" -prune -o \
  -path "*/__pycache__/*" -prune -o \
  -type f -print | sort

echo "Project skeleton check passed."
