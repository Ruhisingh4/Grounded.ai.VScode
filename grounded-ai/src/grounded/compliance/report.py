"""Compliance report: what is in the library, under which licence, and how often it was cited."""

import json
from typing import Any, Dict, List

from sqlalchemy import func
from sqlmodel import Session, select

from grounded.models.db import AuditEvent, Document


def build_compliance_report(session: Session) -> Dict[str, Any]:
    citation_rows = session.exec(
        select(AuditEvent.document_id, func.count(AuditEvent.id), func.max(AuditEvent.timestamp))
        .where(AuditEvent.action == "cite")
        .group_by(AuditEvent.document_id)
    ).all()
    citations = {doc_id: (count, last) for doc_id, count, last in citation_rows}

    documents: List[Dict[str, Any]] = []
    for doc in session.exec(select(Document).order_by(Document.id)):
        count, last = citations.get(doc.id, (0, None))
        documents.append(
            {
                "document_id": doc.id,
                "title": doc.title,
                "owner": doc.owner,
                "licence": doc.licence,
                "jurisdiction": doc.jurisdiction,
                "source_url": doc.source_url,
                "chunk_count": doc.chunk_count,
                "times_cited": count,
                "last_cited": last,
            }
        )

    takedowns = []
    for event in session.exec(
        select(AuditEvent).where(AuditEvent.action == "takedown").order_by(AuditEvent.id.desc())
    ):
        try:
            details = json.loads(event.details) if event.details else {}
        except ValueError:
            details = {"raw": event.details}
        takedowns.append(
            {"document_id": event.document_id, "timestamp": event.timestamp, **details}
        )

    licences: Dict[str, int] = {}
    for doc in documents:
        licences[doc["licence"]] = licences.get(doc["licence"], 0) + 1

    total_queries = session.exec(
        select(func.count(AuditEvent.id)).where(AuditEvent.action == "query")
    ).one()

    return {
        "documents": documents,
        "licence_breakdown": licences,
        "takedowns": takedowns,
        "total_queries": total_queries,
    }
