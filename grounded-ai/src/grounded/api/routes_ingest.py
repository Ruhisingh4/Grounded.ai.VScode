from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List
from grounded.models.schemas import DocumentCreate, DocumentResponse
from grounded.ingestion.pipeline import ingest_document

router = APIRouter()

@router.post("/documents", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...), metadata: DocumentCreate):
    """
    Ingest a document and return the document ID and chunk count.
    
    Args:
        file (UploadFile): The document file to be uploaded.
        metadata (DocumentCreate): Metadata associated with the document.

    Returns:
        DocumentResponse: The response containing the document ID and chunk count.
    """
    try:
        document_id, chunk_count = await ingest_document(file, metadata)
        return DocumentResponse(id=document_id, chunk_count=chunk_count)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))