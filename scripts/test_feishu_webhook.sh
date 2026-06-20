#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_PORT="${API_PORT:-8130}"
BASE_URL="http://127.0.0.1:$API_PORT"
LOG_DIR="$ROOT_DIR/logs"
LOG_FILE="$LOG_DIR/test_feishu_webhook.log"
TOKEN="${FEISHU_VERIFICATION_TOKEN:-local-test-token}"

mkdir -p "$LOG_DIR"

cleanup() {
  if [ -n "${API_PID:-}" ]; then
    kill "$API_PID" >/dev/null 2>&1 || true
    wait "$API_PID" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

cd "$ROOT_DIR"
echo "Starting temporary API on $BASE_URL ..."
API_PORT="$API_PORT" FEISHU_VERIFICATION_TOKEN="$TOKEN" ./scripts/start_api.sh >"$LOG_FILE" 2>&1 &
API_PID=$!

for _ in $(seq 1 30); do
  if curl -fsS "$BASE_URL/health" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

if ! curl -fsS "$BASE_URL/health" >/dev/null 2>&1; then
  echo "API failed to start. Recent log:"
  tail -40 "$LOG_FILE" || true
  exit 1
fi

echo "1/4 URL verification"
verification_response="$(
  curl -fsS -X POST "$BASE_URL/api/im/feishu/webhook" \
    -H "Content-Type: application/json" \
    -d '{"type":"url_verification","challenge":"challenge-local"}'
)"
echo "$verification_response"
echo "$verification_response" | grep -q '"challenge":"challenge-local"'

echo "2/4 Message reply"
message_response="$(
  curl -fsS -X POST "$BASE_URL/api/im/feishu/webhook" \
    -H "Content-Type: application/json" \
    -d "{
      \"header\": {\"token\": \"$TOKEN\"},
      \"event\": {
        \"sender\": {\"sender_id\": {\"open_id\": \"ou_local_001\"}},
        \"message\": {
          \"message_id\": \"om_local_001\",
          \"chat_id\": \"oc_local_group\",
          \"content\": \"{\\\"text\\\":\\\"@小苏 员工 001 是哪个部门的？\\\"}\"
        }
      }
    }"
)"
echo "$message_response"
echo "$message_response" | grep -q "研发部"
echo "$message_response" | grep -q "get_employee"

echo "3/4 Multi-turn context"
followup_response="$(
  curl -fsS -X POST "$BASE_URL/api/im/feishu/webhook" \
    -H "Content-Type: application/json" \
    -d "{
      \"header\": {\"token\": \"$TOKEN\"},
      \"event\": {
        \"sender\": {\"sender_id\": {\"open_id\": \"ou_local_001\"}},
        \"message\": {
          \"message_id\": \"om_local_002\",
          \"chat_id\": \"oc_local_group\",
          \"content\": \"{\\\"text\\\":\\\"他上周来上班几天？\\\"}\"
        }
      }
    }"
)"
echo "$followup_response"
echo "$followup_response" | grep -q "员工 001"

echo "4/4 Verification token rejection"
reject_response="$(
  curl -fsS -X POST "$BASE_URL/api/im/feishu/webhook" \
    -H "Content-Type: application/json" \
    -d '{
      "header": {"token": "wrong-token"},
      "event": {
        "sender": {"sender_id": {"open_id": "ou_local_002"}},
        "message": {
          "message_id": "om_local_003",
          "chat_id": "oc_local_group",
          "content": "{\"text\":\"现在几点？\"}"
        }
      }
    }'
)"
echo "$reject_response"
echo "$reject_response" | grep -q '"code":403'

echo "FEISHU_WEBHOOK_OK"
