import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from xiaosu_api.config import get_settings
from xiaosu_api.document_parser import SUPPORTED_EXTENSIONS, parse_document
from xiaosu_api.document_schemas import DocumentChunk, DocumentRecord, SearchResult


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _data_dir() -> Path:
    return _project_root() / "data"


def _upload_dir() -> Path:
    configured = Path(get_settings().upload_dir)
    path = configured if configured.is_absolute() else _project_root() / configured
    path.mkdir(parents=True, exist_ok=True)
    return path


def _index_path() -> Path:
    return _data_dir() / "document_index.json"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _load_index() -> tuple[list[DocumentRecord], list[DocumentChunk]]:
    path = _index_path()
    if not path.exists():
        return [], []
    data = json.loads(path.read_text(encoding="utf-8"))
    documents = [DocumentRecord.model_validate(item) for item in data.get("documents", [])]
    chunks = [DocumentChunk.model_validate(item) for item in data.get("chunks", [])]
    return documents, chunks


def _save_index(documents: list[DocumentRecord], chunks: list[DocumentChunk]) -> None:
    _data_dir().mkdir(parents=True, exist_ok=True)
    payload = {
        "documents": [document.model_dump(mode="json") for document in documents],
        "chunks": [chunk.model_dump(mode="json") for chunk in chunks],
    }
    _index_path().write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def list_documents(include_deleted: bool = False) -> list[DocumentRecord]:
    documents, _ = _load_index()
    if include_deleted:
        return documents
    return [document for document in documents if document.status != "deleted"]


def get_document(document_id: str) -> DocumentRecord | None:
    return next((item for item in list_documents(include_deleted=True) if item.id == document_id), None)


def index_document(filename: str, content: bytes, content_type: str = "application/octet-stream") -> DocumentRecord:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported document type: {extension}")

    documents, chunks = _load_index()
    now = _now()
    document_id = uuid4().hex
    safe_name = Path(filename).name
    stored_path = _upload_dir() / f"{document_id}{extension}"

    documents = [
        document.model_copy(update={"status": "deleted", "updated_at": now})
        if document.filename == safe_name and document.status != "deleted"
        else document
        for document in documents
    ]
    chunks = [chunk for chunk in chunks if chunk.filename != safe_name]

    stored_path.write_bytes(content)
    record = DocumentRecord(
        id=document_id,
        filename=safe_name,
        content_type=content_type,
        size_bytes=len(content),
        status="pending",
        created_at=now,
        updated_at=now,
    )
    documents.append(record)

    try:
        text = parse_document(stored_path)
        new_chunks = _chunk_text(document_id, safe_name, text)
        record = record.model_copy(
            update={
                "status": "indexed",
                "chunk_count": len(new_chunks),
                "updated_at": _now(),
            }
        )
        documents[-1] = record
        chunks.extend(new_chunks)
    except Exception as exc:
        record = record.model_copy(update={"status": "failed", "error": str(exc), "updated_at": _now()})
        documents[-1] = record

    _save_index(documents, chunks)
    return record


def delete_document(document_id: str) -> bool:
    documents, chunks = _load_index()
    now = _now()
    found = False
    filename: str | None = None
    for index, document in enumerate(documents):
        if document.id == document_id and document.status != "deleted":
            found = True
            filename = document.filename
            documents[index] = document.model_copy(update={"status": "deleted", "updated_at": now})
            break
    if not found:
        return False
    chunks = [chunk for chunk in chunks if chunk.document_id != document_id]
    _save_index(documents, chunks)
    if filename:
        for path in _upload_dir().glob(f"{document_id}.*"):
            path.unlink(missing_ok=True)
    return True


def search_documents(query: str, limit: int = 5) -> list[SearchResult]:
    _, chunks = _load_index()
    query_terms = _tokenize(query)
    if not query_terms:
        return []

    scored: list[SearchResult] = []
    for chunk in chunks:
        text_terms = _tokenize(chunk.text)
        if not text_terms:
            continue
        overlap = query_terms.intersection(text_terms)
        phrase_bonus = 1.0 if query.strip() and query.strip() in chunk.text else 0.0
        score = len(overlap) / max(len(query_terms), 1) + phrase_bonus
        if score > 0:
            scored.append(
                SearchResult(
                    document_id=chunk.document_id,
                    chunk_id=chunk.id,
                    filename=chunk.filename,
                    position=chunk.position,
                    score=round(score, 4),
                    text=chunk.text,
                )
            )
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:limit]


def reset_document_index() -> None:
    index = _index_path()
    if index.exists():
        index.unlink()
    upload_dir = _upload_dir()
    for path in upload_dir.iterdir():
        if path.name != ".gitkeep":
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()


def _chunk_text(document_id: str, filename: str, text: str, max_chars: int = 800) -> list[DocumentChunk]:
    parts = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks: list[DocumentChunk] = []
    buffer = ""
    for part in parts:
        if buffer and len(buffer) + len(part) + 2 > max_chars:
            chunks.append(_make_chunk(document_id, filename, len(chunks), buffer))
            buffer = part
        else:
            buffer = f"{buffer}\n\n{part}".strip()
    if buffer:
        chunks.append(_make_chunk(document_id, filename, len(chunks), buffer))
    return chunks


def _make_chunk(document_id: str, filename: str, position: int, text: str) -> DocumentChunk:
    return DocumentChunk(
        id=f"{document_id}-{position}",
        document_id=document_id,
        filename=filename,
        position=position,
        text=text,
    )


def _tokenize(text: str) -> set[str]:
    lowered = text.lower()
    words = set(re.findall(r"[a-z0-9]+", lowered))
    chinese_blocks = re.findall(r"[\u4e00-\u9fff]+", lowered)
    chinese_terms: set[str] = set()
    for block in chinese_blocks:
        chinese_terms.add(block)
        for size in range(2, 5):
            chinese_terms.update(block[index : index + size] for index in range(0, len(block) - size + 1))
    return words | chinese_terms
