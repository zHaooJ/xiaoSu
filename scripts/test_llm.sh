#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [ -f ".env" ]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

if [ "${LLM_PROVIDER:-mock}" = "openai_compatible" ] && {
  [ -z "${LLM_API_KEY:-}" ] || [ "${LLM_API_KEY:-}" = "replace-with-your-deepseek-api-key" ] || [ "${LLM_API_KEY:-}" = "replace-me" ];
}; then
  echo "LLM_API_KEY is not configured in .env. Put your DeepSeek API key into .env first." >&2
  exit 2
fi

cd "$ROOT_DIR/apps/api"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$ROOT_DIR/.uv-cache}"

uv run python - <<'PY'
from xiaosu_api.chat_schemas import Citation
from xiaosu_api.llm import create_llm_provider

provider = create_llm_provider()
citation = Citation(
    document_id="demo-doc",
    chunk_id="demo-chunk",
    filename="员工手册.md",
    position=0,
    text="员工每年享有 10 天年假，入职满一年后可使用。",
)

answer = provider.generate_answer("员工每年有几天年假？", [citation], [])
print("LLM_PROVIDER_OK")
print(answer[:300])
PY
