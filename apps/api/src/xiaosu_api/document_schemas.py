from datetime import datetime
from typing import Literal

from pydantic import BaseModel


DocumentStatus = Literal["pending", "indexed", "failed", "deleted"]


class DocumentRecord(BaseModel):
    id: str
    filename: str
    content_type: str
    size_bytes: int
    status: DocumentStatus
    chunk_count: int = 0
    error: str | None = None
    created_at: datetime
    updated_at: datetime


class DocumentChunk(BaseModel):
    id: str
    document_id: str
    filename: str
    position: int
    text: str


class SearchResult(BaseModel):
    document_id: str
    chunk_id: str
    filename: str
    position: int
    score: float
    text: str


class DocumentSearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
