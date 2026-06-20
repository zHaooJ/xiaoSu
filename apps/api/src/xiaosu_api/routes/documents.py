from fastapi import APIRouter, File, HTTPException, UploadFile

from xiaosu_api.document_index import delete_document, index_document, list_documents, search_documents
from xiaosu_api.document_schemas import DocumentRecord, DocumentSearchResponse

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("", response_model=DocumentRecord)
async def upload_document(file: UploadFile = File(...)) -> DocumentRecord:
    content = await file.read()
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    try:
        return index_document(
            filename=file.filename,
            content=content,
            content_type=file.content_type or "application/octet-stream",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=list[DocumentRecord])
def get_documents() -> list[DocumentRecord]:
    return list_documents()


@router.get("/search", response_model=DocumentSearchResponse)
def search(query: str, limit: int = 5) -> DocumentSearchResponse:
    return DocumentSearchResponse(query=query, results=search_documents(query=query, limit=limit))


@router.delete("/{document_id}", response_model=dict[str, bool])
def remove_document(document_id: str) -> dict[str, bool]:
    if not delete_document(document_id):
        raise HTTPException(status_code=404, detail=f"Document {document_id} not found")
    return {"deleted": True}
