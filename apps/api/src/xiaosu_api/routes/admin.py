from fastapi import APIRouter

from xiaosu_api.admin_schemas import AdminDashboard, ConversationLog
from xiaosu_api.chat_memory import chat_memory
from xiaosu_api.document_index import list_documents
from xiaosu_api.im_service import im_service
from xiaosu_api.tool_log import tool_call_log
from xiaosu_api.tool_schemas import ToolCallRecord

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/dashboard", response_model=AdminDashboard)
def get_dashboard() -> AdminDashboard:
    return AdminDashboard(
        documents=list_documents(),
        conversations=get_conversations(),
        tool_calls=tool_call_log.list(),
        im_status=im_service.status(),
    )


@router.get("/conversations", response_model=list[ConversationLog])
def get_conversations() -> list[ConversationLog]:
    return [ConversationLog.model_validate(item) for item in chat_memory.list_conversations()]


@router.get("/tool-calls", response_model=list[ToolCallRecord])
def get_tool_calls() -> list[ToolCallRecord]:
    return tool_call_log.list()
