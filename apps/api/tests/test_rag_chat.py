import pytest

from xiaosu_api.chat_memory import chat_memory
from xiaosu_api.chat_schemas import ChatRequest
from xiaosu_api.document_index import index_document, reset_document_index
from xiaosu_api.rag_service import RagService
from xiaosu_api.main import create_app


@pytest.fixture(autouse=True)
def clean_state() -> None:
    reset_document_index()
    chat_memory.reset()
    yield
    reset_document_index()
    chat_memory.reset()


def test_app_registers_chat_routes() -> None:
    app = create_app()
    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/api/chat" in paths
    assert "/api/chat/stream" in paths


def test_rag_answer_contains_citation() -> None:
    index_document(
        filename="员工手册.md",
        content="年假制度\n\n员工每年享有 10 天年假，入职满一年后可使用。".encode("utf-8"),
        content_type="text/markdown",
    )
    service = RagService()

    response = service.answer(
        ChatRequest(message="员工每年有几天年假？", user_id="u1", conversation_id="c1")
    )

    assert response.status == "answered"
    assert response.citations
    assert response.citations[0].filename == "员工手册.md"
    assert "10 天年假" in response.answer
    assert response.used_tools == ["document_search"]


def test_rag_refuses_when_no_document_matches() -> None:
    index_document(
        filename="员工手册.md",
        content="员工每年享有 10 天年假。".encode("utf-8"),
        content_type="text/markdown",
    )
    service = RagService()

    response = service.answer(
        ChatRequest(message="CEO 的家庭住址是什么？", user_id="u1", conversation_id="c1")
    )

    assert response.status == "not_found"
    assert response.citations == []
    assert "没有找到" in response.answer


def test_chat_history_is_isolated_by_user_and_conversation() -> None:
    index_document(
        filename="新人入职指南.md",
        content="新人第一天需要开通账号并参加入职培训。".encode("utf-8"),
        content_type="text/markdown",
    )
    service = RagService()

    service.answer(ChatRequest(message="新人第一天要做什么？", user_id="u1", conversation_id="c1"))
    service.answer(ChatRequest(message="再详细讲讲", user_id="u1", conversation_id="c1"))

    same_history = chat_memory.get_history("u1", "c1")
    other_history = chat_memory.get_history("u2", "c1")

    assert len(same_history) == 4
    assert other_history == []
    assert "结合上一轮回答" in same_history[-1].content


def test_stream_answer_yields_chunks() -> None:
    index_document(
        filename="FAQ.txt",
        content="报销发票需要提供发票原件、审批单和付款凭证。".encode("utf-8"),
        content_type="text/plain",
    )
    service = RagService()

    chunks = list(
        service.stream_answer(
            ChatRequest(message="报销发票需要什么材料？", user_id="u1", conversation_id="c1")
        )
    )

    assert len(chunks) > 1
    assert "报销发票" in "".join(chunks)
