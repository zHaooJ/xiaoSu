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

if [ "${LLM_PROVIDER:-mock}" != "openai_compatible" ]; then
  echo "Set LLM_PROVIDER=openai_compatible in .env first." >&2
  exit 2
fi

if [ "${AGENT_PLANNER:-mock}" != "llm" ]; then
  echo "Set AGENT_PLANNER=llm in .env first." >&2
  exit 2
fi

cd "$ROOT_DIR/apps/api"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$ROOT_DIR/.uv-cache}"

uv run python - <<'PY'
from xiaosu_api.agent_service import AgentService
from xiaosu_api.tool_schemas import AgentRequest

service = AgentService()
response = service.answer(
    AgentRequest(
        message="员工 001 是哪个部门的？",
        user_id="llm-test-user",
        conversation_id="llm-test-conversation",
    )
)
print("AGENT_LLM_PLANNER_OK")
print("used_tools=", response.used_tools)
print(response.answer)
PY
