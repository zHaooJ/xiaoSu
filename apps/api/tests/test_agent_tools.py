import pytest

from xiaosu_api.agent_service import AgentService
from xiaosu_api.chat_memory import chat_memory
from xiaosu_api.document_index import index_document, reset_document_index
from xiaosu_api.main import create_app
from xiaosu_api.tool_log import tool_call_log
from xiaosu_api.tool_schemas import AgentRequest


@pytest.fixture(autouse=True)
def clean_agent_state() -> None:
    reset_document_index()
    chat_memory.reset()
    tool_call_log.reset()
    yield
    reset_document_index()
    chat_memory.reset()
    tool_call_log.reset()


def test_app_registers_agent_routes() -> None:
    app = create_app()
    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/api/agent" in paths
    assert "/api/agent/tool-calls" in paths


def test_agent_gets_employee_department() -> None:
    service = AgentService()

    response = service.answer(AgentRequest(message="员工 001 是哪个部门的？", user_id="u1", conversation_id="c1"))

    assert response.status == "answered"
    assert response.used_tools == ["get_employee"]
    assert "研发部" in response.answer
    assert response.tool_calls[0].success is True


def test_agent_summarizes_orders() -> None:
    service = AgentService()

    response = service.answer(AgentRequest(message="上周一共多少订单？", user_id="u1", conversation_id="c1"))

    assert response.status == "answered"
    assert response.used_tools == ["summarize_orders"]
    assert "订单共" in response.answer
    assert response.tool_calls[0].result["count"] == 12


def test_agent_gets_current_time() -> None:
    service = AgentService()

    response = service.answer(AgentRequest(message="现在几点？", user_id="u1", conversation_id="c1"))

    assert response.status == "answered"
    assert response.used_tools == ["current_time"]
    assert "当前时间" in response.answer


def test_agent_uses_calculator() -> None:
    service = AgentService()

    response = service.answer(AgentRequest(message="12 * (3 + 2)", user_id="u1", conversation_id="c1"))

    assert response.status == "answered"
    assert response.used_tools == ["calculator"]
    assert "60.0" in response.answer


def test_agent_resolves_follow_up_employee_attendance() -> None:
    service = AgentService()

    first = service.answer(AgentRequest(message="员工 001 是哪个部门的？", user_id="u1", conversation_id="c1"))
    second = service.answer(AgentRequest(message="他上周来上班几天？", user_id="u1", conversation_id="c1"))

    assert first.used_tools == ["get_employee"]
    assert second.used_tools == ["get_attendance"]
    assert "员工 001" in second.answer
    assert "4 天" in second.answer


def test_agent_falls_back_to_document_search() -> None:
    index_document(
        filename="员工手册.md",
        content="报销发票需要提供发票原件、审批单和付款凭证。".encode("utf-8"),
        content_type="text/markdown",
    )
    service = AgentService()

    response = service.answer(AgentRequest(message="报销发票需要什么材料？", user_id="u1", conversation_id="c1"))

    assert response.status == "answered"
    assert response.used_tools == ["document_search"]
    assert "付款凭证" in response.answer
    assert response.tool_calls == []


def test_tool_call_log_records_calls() -> None:
    service = AgentService()

    service.answer(AgentRequest(message="员工 001 是哪个部门的？", user_id="u1", conversation_id="c1"))
    records = tool_call_log.list()

    assert len(records) == 1
    assert records[0].tool_name == "get_employee"
    assert records[0].arguments == {"emp_id": "001"}
