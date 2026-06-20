import pytest

from xiaosu_api.agent_service import AgentService
from xiaosu_api.chat_memory import chat_memory
from xiaosu_api.document_index import index_document, reset_document_index
from xiaosu_api.routes.admin import get_conversations, get_dashboard, get_tool_calls
from xiaosu_api.main import create_app
from xiaosu_api.tool_log import tool_call_log
from xiaosu_api.tool_schemas import AgentRequest


@pytest.fixture(autouse=True)
def clean_admin_state() -> None:
    reset_document_index()
    chat_memory.reset()
    tool_call_log.reset()
    yield
    reset_document_index()
    chat_memory.reset()
    tool_call_log.reset()


def test_app_registers_admin_routes() -> None:
    app = create_app()
    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/api/admin/dashboard" in paths
    assert "/api/admin/conversations" in paths
    assert "/api/admin/tool-calls" in paths


def test_admin_dashboard_collects_documents_conversations_and_tools() -> None:
    index_document(
        filename="员工手册.md",
        content="员工每年享有 10 天年假。".encode("utf-8"),
        content_type="text/markdown",
    )
    AgentService().answer(
        AgentRequest(message="员工 001 是哪个部门的？", user_id="u1", conversation_id="c1")
    )

    dashboard = get_dashboard()

    assert len(dashboard.documents) == 1
    assert len(dashboard.conversations) == 1
    assert dashboard.conversations[0].message_count == 2
    assert len(dashboard.tool_calls) == 1
    assert dashboard.tool_calls[0].tool_name == "get_employee"
    assert dashboard.im_status.provider == "dingtalk"


def test_admin_log_endpoints_return_current_state() -> None:
    AgentService().answer(
        AgentRequest(message="现在几点？", user_id="u1", conversation_id="c1")
    )

    conversations = get_conversations()
    tool_calls = get_tool_calls()

    assert conversations[0].user_id == "u1"
    assert conversations[0].conversation_id == "c1"
    assert tool_calls[0].tool_name == "current_time"
