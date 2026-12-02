"""Append-only audit log stored in the audit_log table."""

import json
from typing import Any, List, Mapping, Optional, Union

from sqlmodel import Session, select

from grounded.models.db import AuditEvent


def log_event(
    session: Session,
    action: str,
    document_id: Optional[int] = None,
    details: Union[str, Mapping[str, Any], None] = None,
) -> AuditEvent:
    """Add an audit event to the session. The caller commits."""
    if details is None:
        details = ""
    elif not isinstance(details, str):
        details = json.dumps(details, default=str)
    event = AuditEvent(action=action, document_id=document_id, details=details)
    session.add(event)
    return event


def get_audit_logs(
    session: Session, limit: int = 200, action: Optional[str] = None
) -> List[AuditEvent]:
    query = select(AuditEvent)
    if action:
        query = query.where(AuditEvent.action == action)
    query = query.order_by(AuditEvent.id.desc()).limit(limit)
    return list(session.exec(query))
