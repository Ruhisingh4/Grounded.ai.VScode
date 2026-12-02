"""Takedown, audit log, compliance report and stats."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlmodel import Session, select

from grounded.api.deps import get_index, get_session
from grounded.compliance.audit_log import get_audit_logs
from grounded.compliance.report import build_compliance_report
from grounded.config import settings
from grounded.index.hybrid import HybridIndex
from grounded.index.takedown import takedown_document
from grounded.models.db import AuditEvent, Chunk, Document
from grounded.models.schemas import AuditEventOut, TakedownResponse

router = APIRouter(tags=["compliance"])


@router.delete("/documents/{document_id}", response_model=TakedownResponse)
def takedown(
    document_id: int,
    reason: str = Query("", max_length=500),
    session: Session = Depends(get_session),
):
    """Takedown: delete a document, its chunks and its index entries; log it."""
    if not takedown_document(session, document_id, reason):
        raise HTTPException(404, "Document not found")
    return TakedownResponse(document_id=document_id, deleted=True)


@router.get("/audit", response_model=list[AuditEventOut])
def audit(
    limit: int = Query(200, ge=1, le=1000),
    action: str | None = None,
    session: Session = Depends(get_session),
):
    return get_audit_logs(session, limit=limit, action=action)


@router.get("/audit/report")
def compliance_report(session: Session = Depends(get_session)):
    return build_compliance_report(session)


@router.get("/stats")
def stats(session: Session = Depends(get_session), index: HybridIndex = Depends(get_index)):
    index.sync(session)
    return {
        "documents": session.exec(select(func.count(Document.id))).one(),
        "chunks": session.exec(select(func.count(Chunk.id))).one(),
        "audit_events": session.exec(select(func.count(AuditEvent.id))).one(),
        "database": "postgres" if settings.database_url.startswith("postgres") else "sqlite",
        "generation": "llm:" + settings.llm_model if settings.llm_api_key else "extractive",
        "default_jurisdiction": settings.jurisdiction,
        "retrieval": "hybrid (BM25 + LSA, RRF, MMR)" if index.semantic.available else "bm25",
        "semantic_dims": index.semantic.dims,
        "vocabulary": len(index.semantic.vocab),
    }
