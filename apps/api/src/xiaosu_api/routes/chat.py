from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from xiaosu_api.chat_schemas import ChatRequest, ChatResponse
from xiaosu_api.rag_service import rag_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    return rag_service.answer(request)


@router.post("/stream")
def stream_chat(request: ChatRequest) -> StreamingResponse:
    return StreamingResponse(rag_service.stream_answer(request), media_type="text/plain; charset=utf-8")
