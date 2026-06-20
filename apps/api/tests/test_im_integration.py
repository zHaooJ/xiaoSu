import pytest

from xiaosu_api.agent_service import agent_service
from xiaosu_api.chat_memory import chat_memory
from xiaosu_api.document_index import reset_document_index
from xiaosu_api.im_adapters import DingtalkAdapter, FeishuAdapter
from xiaosu_api.im_service import ImService, im_service
from xiaosu_api.main import create_app
from xiaosu_api.tool_log import tool_call_log


@pytest.fixture(autouse=True)
def clean_im_state() -> None:
    reset_document_index()
    chat_memory.reset()
    tool_call_log.reset()
    yield
    reset_document_index()
    chat_memory.reset()
    tool_call_log.reset()


class FakeFeishuClient:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def reply_text(self, message_id: str, text: str) -> dict:
        self.sent.append((message_id, text))
        return {"sent": True, "message_id": message_id}


@pytest.fixture
def feishu_service() -> ImService:
    return ImService(feishu_client=FakeFeishuClient())


def test_app_registers_im_routes() -> None:
    app = create_app()
    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/api/im/status" in paths
    assert "/api/im/dingtalk/webhook" in paths
    assert "/api/im/feishu/webhook" in paths


def test_dingtalk_adapter_parses_at_message() -> None:
    adapter = DingtalkAdapter()

    message = adapter.parse_event(
        {
            "senderStaffId": "u001",
            "conversationId": "group001",
            "text": {"content": "@小苏 员工 001 是哪个部门的？"},
        }
    )

    assert message.user_id == "u001"
    assert message.conversation_id == "group001"
    assert message.text == "员工 001 是哪个部门的？"


def test_dingtalk_webhook_replies_with_agent_result() -> None:
    reply = im_service.handle_dingtalk_event(
        {
            "senderStaffId": "u001",
            "conversationId": "group001",
            "text": {"content": "@小苏 员工 001 是哪个部门的？"},
        }
    )

    assert reply.raw["msgtype"] == "text"
    assert "研发部" in reply.raw["text"]["content"]
    assert "get_employee" in reply.raw["text"]["content"]


def test_dingtalk_multiturn_context_isolated_by_user_and_group() -> None:
    im_service.handle_dingtalk_event(
        {
            "senderStaffId": "u001",
            "conversationId": "group001",
            "text": {"content": "@小苏 员工 001 是哪个部门的？"},
        }
    )
    same_user_reply = im_service.handle_dingtalk_event(
        {
            "senderStaffId": "u001",
            "conversationId": "group001",
            "text": {"content": "@小苏 他上周来上班几天？"},
        }
    )
    other_user_reply = im_service.handle_dingtalk_event(
        {
            "senderStaffId": "u002",
            "conversationId": "group001",
            "text": {"content": "@小苏 他上周来上班几天？"},
        }
    )

    assert "员工 001" in same_user_reply.text
    assert "没有找到" in other_user_reply.text or "文档里没有找到" in other_user_reply.text


def test_dingtalk_empty_message_has_friendly_reply() -> None:
    reply = im_service.handle_dingtalk_event(
        {
            "senderStaffId": "u001",
            "conversationId": "group001",
            "text": {"content": "@小苏 "},
        }
    )

    assert "没有收到有效文本" in reply.text


def test_dingtalk_error_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_answer(_request):
        raise RuntimeError("model timeout")

    monkeypatch.setattr(agent_service, "answer", broken_answer)

    reply = im_service.handle_dingtalk_event(
        {
            "senderStaffId": "u001",
            "conversationId": "group001",
            "text": {"content": "@小苏 现在几点？"},
        }
    )

    assert "暂时无法完成" in reply.text


def test_im_status_shape() -> None:
    status = ImService().status()

    assert status.provider == "dingtalk"
    assert isinstance(status.configured, bool)
    assert isinstance(status.app_key_present, bool)
    assert isinstance(status.feishu_app_id_present, bool)


def test_feishu_url_verification() -> None:
    response = im_service.handle_feishu_event(
        {"type": "url_verification", "challenge": "abc123"}
    )

    assert response == {"challenge": "abc123"}


def test_feishu_adapter_parses_message() -> None:
    adapter = FeishuAdapter()

    message = adapter.parse_event(
        {
            "event": {
                "sender": {"sender_id": {"open_id": "ou_001"}},
                "message": {
                    "chat_id": "oc_group",
                    "content": "{\"text\":\"@小苏 员工 001 是哪个部门的？\"}",
                },
            }
        }
    )

    assert message.provider == "feishu"
    assert message.user_id == "ou_001"
    assert message.conversation_id == "oc_group"
    assert message.text == "员工 001 是哪个部门的？"


def test_feishu_webhook_replies_with_agent_result(feishu_service: ImService) -> None:
    response = feishu_service.handle_feishu_event(
        {
            "event": {
                "sender": {"sender_id": {"open_id": "ou_001"}},
                "message": {
                    "message_id": "om_001",
                    "chat_id": "oc_group",
                    "content": "{\"text\":\"@小苏 员工 001 是哪个部门的？\"}",
                },
            }
        }
    )

    assert response["local_reply"]["msg_type"] == "text"
    assert "研发部" in response["local_reply"]["content"]["text"]
    assert "get_employee" in response["local_reply"]["content"]["text"]
    assert response["feishu_send"] == {"sent": True, "message_id": "om_001"}


def test_feishu_multiturn_context_isolated(feishu_service: ImService) -> None:
    base_sender = {"sender_id": {"open_id": "ou_001"}}
    feishu_service.handle_feishu_event(
        {
            "event": {
                "sender": base_sender,
                "message": {
                    "message_id": "om_001",
                    "chat_id": "oc_group",
                    "content": "{\"text\":\"员工 001 是哪个部门的？\"}",
                },
            }
        }
    )
    same_user = feishu_service.handle_feishu_event(
        {
            "event": {
                "sender": base_sender,
                "message": {
                    "message_id": "om_002",
                    "chat_id": "oc_group",
                    "content": "{\"text\":\"他上周来上班几天？\"}",
                },
            }
        }
    )
    other_user = feishu_service.handle_feishu_event(
        {
            "event": {
                "sender": {"sender_id": {"open_id": "ou_002"}},
                "message": {
                    "message_id": "om_003",
                    "chat_id": "oc_group",
                    "content": "{\"text\":\"他上周来上班几天？\"}",
                },
            }
        }
    )

    assert "员工 001" in same_user["local_reply"]["content"]["text"]
    assert (
        "没有找到" in other_user["local_reply"]["content"]["text"]
        or "文档里没有找到" in other_user["local_reply"]["content"]["text"]
    )


def test_feishu_verification_token_rejects_invalid(monkeypatch: pytest.MonkeyPatch) -> None:
    from xiaosu_api.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "feishu_verification_token", "expected-token")
    response = ImService(feishu_client=FakeFeishuClient()).handle_feishu_event(
        {
            "header": {"token": "wrong-token"},
            "event": {
                "sender": {"sender_id": {"open_id": "ou_001"}},
                "message": {
                    "message_id": "om_001",
                    "chat_id": "oc_group",
                    "content": "{\"text\":\"现在几点？\"}",
                },
            },
        }
    )

    assert response == {"code": 403, "msg": "invalid verification token"}
