from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ToolCallRecord(BaseModel):
    id: str
    conversation_id: str
    user_id: str
    tool_name: str
    arguments: dict[str, Any]
    result: Any
    success: bool
    error: str | None = None
    elapsed_ms: float
    created_at: datetime


class ToolPlan(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    reason: str


class AgentRequest(BaseModel):
    message: str = Field(min_length=1)
    user_id: str = Field(default="web-admin", min_length=1)
    conversation_id: str = Field(default="default", min_length=1)


class AgentResponse(BaseModel):
    answer: str
    status: Literal["answered", "not_found", "error"]
    conversation_id: str
    used_tools: list[str]
    tool_calls: list[ToolCallRecord]
