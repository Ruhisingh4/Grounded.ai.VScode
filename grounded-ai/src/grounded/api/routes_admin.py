from fastapi import APIRouter, HTTPException
from src.grounded.index.takedown import handle_takedown
from src.grounded.models.schemas import DocumentSchema
from typing import List

router = APIRouter()

@router.delete("/documents/{id}", response_model=DocumentSchema)
async def delete_document(id: int):
    """
    Delete a document by its ID and all associated data.
    """
    success = await handle_takedown(id)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found or could not be deleted.")
    return {"message": "Document and associated data deleted successfully."}

@router.get("/audit", response_model=List[DocumentSchema])
async def get_audit_logs():
    """
    Retrieve audit logs for compliance tracking.
    """
    # Placeholder for actual audit log retrieval logic
    return []

@router.get("/stats")
async def get_stats():
    """
    Retrieve statistics about the documents and chunks in the system.
    """
    # Placeholder for actual statistics retrieval logic
    return {"message": "Statistics retrieval not implemented yet."}

@router.get("/health")
async def health_check():
    """
    Health check endpoint to verify the API is running.
    """
    return {"status": "healthy"}