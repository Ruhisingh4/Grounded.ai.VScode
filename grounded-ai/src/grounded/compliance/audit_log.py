"""Append-only audit log stored in the audit_log table."""

import json
from collections.abc import Mapping
from typing import Any

from sqlmodel import Session, select

from grounded.models.db import AuditEvent


def log_event(
    session: Session,
    action: str,
    document_id: int | None = None,
    details: str | Mapping[str, Any] | None = None,
) -> AuditEvent:
    """Add an audit event to the session. The caller commits."""
    if details is None:
        details = ""
    elif not isinstance(details, str):
        details = json.dumps(details, default=str)
    event = AuditEvent(action=action, document_id=document_id, details=details)
    session.add(event)
    return event


def get_audit_logs(session: Session, limit: int = 200, action: str | None = None) -> list[AuditEvent]:
    query = select(AuditEvent)
    if action:
        query = query.where(AuditEvent.action == action)
    query = query.order_by(AuditEvent.id.desc()).limit(limit)
    return list(session.exec(query))
