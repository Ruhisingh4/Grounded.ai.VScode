"""Takedown: remove a document and all of its chunks, and record it in the audit log."""

from typing import List

from sqlalchemy import delete
from sqlmodel import Session

from grounded.compliance.audit_log import get_audit_logs, log_event
from grounded.models.db import AuditEvent, Chunk, Document


def takedown_document(session: Session, document_id: int, reason: str = "") -> bool:
    """Delete the document and its chunks. Returns False if it does not exist."""
    document = session.get(Document, document_id)
    if document is None:
        return False
    details = {
        "title": document.title,
        "owner": document.owner,
        "licence": document.licence,
        "reason": reason,
    }
    session.execute(delete(Chunk).where(Chunk.document_id == document_id))
    session.delete(document)
    log_event(session, "takedown", document_id, details)
    session.commit()
    # The BM25 index notices the changed chunk table on its next sync.
    return True


def list_takedowns(session: Session) -> List[AuditEvent]:
    return get_audit_logs(session, action="takedown")
