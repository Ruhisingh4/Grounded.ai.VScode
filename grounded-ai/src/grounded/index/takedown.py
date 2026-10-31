from sqlalchemy.orm import Session
from src.grounded.models.document import Document
from src.grounded.models.chunk import Chunk
from src.grounded.models.audit import AuditEvent
from typing import List

def takedown_document(db: Session, document_id: int) -> None:
    """
    Handle the takedown request for a document by removing it and its associated chunks and vectors.

    Args:
        db (Session): The database session.
        document_id (int): The ID of the document to be taken down.
    """
    # Fetch the document and its associated chunks
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise ValueError("Document not found")

    # Remove associated chunks
    chunks = db.query(Chunk).filter(Chunk.document_id == document_id).all()
    for chunk in chunks:
        db.delete(chunk)

    # Log the takedown event
    audit_event = AuditEvent(action="takedown", document_id=document_id)
    db.add(audit_event)

    # Remove the document
    db.delete(document)
    db.commit()

def list_takedown_requests(db: Session) -> List[AuditEvent]:
    """
    List all takedown requests logged in the audit.

    Args:
        db (Session): The database session.

    Returns:
        List[AuditEvent]: A list of takedown requests.
    """
    return db.query(AuditEvent).filter(AuditEvent.action == "takedown").all()