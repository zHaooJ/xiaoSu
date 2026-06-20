from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from xiaosu_api.document_schemas import SearchResult


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    user_id: str = Field(default="web-admin", min_length=1)
    conversation_id: str = Field(default="default", min_length=1)
    stream: bool = False


class Citation(BaseModel):
    document_id: str
    chunk_id: str
    filename: str
    position: int
    text: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    status: Literal["answered", "not_found", "error"]
    conversation_id: str
    used_tools: list[str] = Field(default_factory=list)
    token_usage: int = 0


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    citations: list[Citation] = Field(default_factory=list)


class RetrievedContext(BaseModel):
    query: str
    results: list[SearchResult]
