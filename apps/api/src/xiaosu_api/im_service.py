from xiaosu_api.agent_service import agent_service
from xiaosu_api.feishu_client import FeishuClient
from xiaosu_api.im_adapters import DingtalkAdapter, FeishuAdapter
from xiaosu_api.im_schemas import ImReply, ImStatus
from xiaosu_api.config import get_settings
from xiaosu_api.tool_schemas import AgentRequest


class ImService:
    def __init__(
        self,
        dingtalk: DingtalkAdapter | None = None,
        feishu: FeishuAdapter | None = None,
        feishu_client: FeishuClient | None = None,
    ) -> None:
        self.dingtalk = dingtalk or DingtalkAdapter()
        self.feishu = feishu or FeishuAdapter()
        settings = get_settings()
        self.feishu_client = feishu_client or FeishuClient(
            app_id=settings.feishu_app_id,
            app_secret=settings.feishu_app_secret,
        )

    def handle_dingtalk_event(self, payload: dict) -> ImReply:
        message = self.dingtalk.parse_event(payload)
        if not message.text:
            return self.dingtalk.format_text_reply(message, "小苏没有收到有效文本内容，请重新发送。")

        try:
            response = agent_service.answer(
                AgentRequest(
                    message=message.text,
                    user_id=f"dingtalk:{message.user_id}",
                    conversation_id=f"dingtalk:{message.conversation_id}",
                )
            )
            reply_text = _format_agent_reply(response.answer, response.used_tools)
        except Exception:
            reply_text = "小苏暂时无法完成这个问题，可能是后端服务不可用。请稍后再试，或联系管理员查看后台日志。"
        return self.dingtalk.format_text_reply(message, reply_text)

    def handle_feishu_event(self, payload: dict):
        verification = self.feishu.handle_url_verification(payload)
        if verification is not None:
            return verification

        settings = get_settings()
        if not self.feishu.verify_token(payload, settings.feishu_verification_token):
            return {"code": 403, "msg": "invalid verification token"}

        message = self.feishu.parse_event(payload)
        if not message.text:
            return self.feishu.format_text_reply(message, "小苏没有收到有效文本内容，请重新发送。").raw

        try:
            response = agent_service.answer(
                AgentRequest(
                    message=message.text,
                    user_id=f"feishu:{message.user_id}",
                    conversation_id=f"feishu:{message.conversation_id}",
                )
            )
            reply_text = _format_agent_reply(response.answer, response.used_tools)
        except Exception:
            reply_text = "小苏暂时无法完成这个问题，可能是后端服务不可用。请稍后再试，或联系管理员查看后台日志。"
        local_reply = self.feishu.format_text_reply(message, reply_text).raw
        sent = self.feishu_client.reply_text(message.message_id or "", reply_text)
        return {"local_reply": local_reply, "feishu_send": sent}

    def status(self) -> ImStatus:
        settings = get_settings()
        return ImStatus(
            provider=settings.im_provider,
            configured=bool(settings.im_app_key and settings.im_app_secret),
            app_key_present=bool(settings.im_app_key),
            app_secret_present=bool(settings.im_app_secret),
            webhook_token_present=bool(settings.im_webhook_token),
            feishu_app_id_present=bool(settings.feishu_app_id),
            feishu_app_secret_present=bool(settings.feishu_app_secret),
            feishu_verification_token_present=bool(settings.feishu_verification_token),
        )


im_service = ImService()


def _format_agent_reply(answer: str, used_tools: list[str]) -> str:
    if used_tools:
        return f"{answer}\n\n工具：{', '.join(used_tools)}"
    return answer
