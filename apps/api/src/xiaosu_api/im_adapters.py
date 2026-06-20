from typing import Any

from xiaosu_api.im_schemas import ImMessage, ImReply


class DingtalkAdapter:
    provider = "dingtalk"

    def parse_event(self, payload: dict[str, Any]) -> ImMessage:
        text = _extract_text(payload)
        user_id = str(payload.get("senderStaffId") or payload.get("senderId") or "unknown-user")
        conversation_id = str(payload.get("conversationId") or payload.get("sessionWebhook") or user_id)
        return ImMessage(
            provider="dingtalk",
            user_id=user_id,
            conversation_id=conversation_id,
            text=text,
            raw=payload,
        )

    def format_text_reply(self, message: ImMessage, text: str) -> ImReply:
        raw = {
            "msgtype": "text",
            "text": {"content": text},
        }
        return ImReply(
            provider="dingtalk",
            conversation_id=message.conversation_id,
            text=text,
            raw=raw,
        )


def _extract_text(payload: dict[str, Any]) -> str:
    text = payload.get("text")
    if isinstance(text, dict):
        content = text.get("content", "")
    else:
        content = payload.get("content", "")
    if not isinstance(content, str):
        return ""
    return content.replace("@小苏", "").strip()


class FeishuAdapter:
    provider = "feishu"

    def parse_event(self, payload: dict[str, Any]) -> ImMessage:
        event = payload.get("event", {})
        message = event.get("message", {})
        sender = event.get("sender", {})
        content = _extract_feishu_content(message)
        user_id = (
            sender.get("sender_id", {}).get("open_id")
            or sender.get("sender_id", {}).get("user_id")
            or "unknown-user"
        )
        conversation_id = message.get("chat_id") or user_id
        return ImMessage(
            provider="feishu",
            user_id=str(user_id),
            conversation_id=str(conversation_id),
            text=content,
            message_id=message.get("message_id"),
            raw=payload,
        )

    def format_text_reply(self, message: ImMessage, text: str) -> ImReply:
        raw = {
            "msg_type": "text",
            "content": {"text": text},
        }
        return ImReply(
            provider="feishu",
            conversation_id=message.conversation_id,
            text=text,
            raw=raw,
        )

    def handle_url_verification(self, payload: dict[str, Any]) -> dict[str, str] | None:
        if payload.get("type") == "url_verification" and isinstance(payload.get("challenge"), str):
            return {"challenge": payload["challenge"]}
        return None

    def verify_token(self, payload: dict[str, Any], expected_token: str) -> bool:
        if not expected_token:
            return True
        header = payload.get("header", {})
        token = payload.get("token") or header.get("token")
        return token == expected_token


def _extract_feishu_content(message: dict[str, Any]) -> str:
    import json

    raw_content = message.get("content", "")
    if not isinstance(raw_content, str):
        return ""
    try:
        parsed = json.loads(raw_content)
    except json.JSONDecodeError:
        return raw_content.strip()
    text = parsed.get("text", "")
    if not isinstance(text, str):
        return ""
    return text.replace("@_user_1", "").replace("@小苏", "").strip()
