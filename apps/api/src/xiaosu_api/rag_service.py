from collections.abc import Iterator

from xiaosu_api.chat_memory import chat_memory
from xiaosu_api.chat_schemas import ChatRequest, ChatResponse, Citation
from xiaosu_api.document_index import search_documents
from xiaosu_api.llm import LLMProvider, create_llm_provider, estimate_token_usage


class RagService:
    def __init__(self, llm: LLMProvider | None = None) -> None:
        self.llm = llm or create_llm_provider()

    def answer(self, request: ChatRequest) -> ChatResponse:
        chat_memory.add_user_message(request.user_id, request.conversation_id, request.message)
        history = chat_memory.get_history(request.user_id, request.conversation_id)
        retrieval_query = _build_retrieval_query(request.message, history)
        results = search_documents(retrieval_query, limit=3)
        citations = [_to_citation(result) for result in results]
        answer = self.llm.generate_answer(request.message, citations, history)
        status = "answered" if citations else "not_found"
        response = ChatResponse(
            answer=answer,
            citations=citations,
            status=status,
            conversation_id=request.conversation_id,
            used_tools=["document_search"],
            token_usage=estimate_token_usage(request.message + answer),
        )
        chat_memory.add_assistant_message(
            request.user_id,
            request.conversation_id,
            response.answer,
            response.citations,
        )
        return response

    def stream_answer(self, request: ChatRequest) -> Iterator[str]:
        response = self.answer(request)
        for index in range(0, len(response.answer), 16):
            yield response.answer[index : index + 16]


rag_service = RagService()


def _to_citation(result) -> Citation:
    return Citation(
        document_id=result.document_id,
        chunk_id=result.chunk_id,
        filename=result.filename,
        position=result.position,
        text=result.text,
    )


def _build_retrieval_query(message: str, history) -> str:
    if not _is_follow_up(message):
        return message
    previous_parts = [
        item.content
        for item in reversed(history[:-1])
        if item.role in {"user", "assistant"}
    ][:2]
    return " ".join([message, *previous_parts]).strip()


def _is_follow_up(message: str) -> bool:
    return any(term in message for term in ["再", "详细", "换种", "继续", "它", "这个", "刚才"])
