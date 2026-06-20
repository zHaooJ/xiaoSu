from typing import Any

from pydantic import BaseModel

from xiaosu_api.document_schemas import DocumentRecord
from xiaosu_api.im_schemas import ImStatus
from xiaosu_api.tool_schemas import ToolCallRecord


class ConversationLog(BaseModel):
    user_id: str
    conversation_id: str
    message_count: int
    messages: list[dict[str, Any]]


class AdminDashboard(BaseModel):
    documents: list[DocumentRecord]
    conversations: list[ConversationLog]
    tool_calls: list[ToolCallRecord]
    im_status: ImStatus
