"""Database tables and engine/session helpers.

Uses Postgres (pg8000 driver, e.g. Neon) when DATABASE_URL points at one,
otherwise a local SQLite file.
"""

import ssl
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.pool import NullPool
from sqlmodel import Field, Session, SQLModel, create_engine

from grounded.config import settings


# SQLite reuses the highest rowid after a delete unless AUTOINCREMENT is set; reused
# ids would make audit entries ambiguous and could hide changes from the BM25 index.
_NO_ID_REUSE = {"sqlite_autoincrement": True}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Document(SQLModel, table=True):
    """A source document plus its provenance metadata."""

    __tablename__ = "documents"
    __table_args__ = _NO_ID_REUSE

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    source_url: str = ""
    owner: str = ""
    licence: str = "Unknown"
    jurisdiction: str = "US"
    filename: str = ""
    ingested_at: datetime = Field(default_factory=utcnow)
    chunk_count: int = 0


class Chunk(SQLModel, table=True):
    """A passage of a document, the unit of retrieval."""

    __tablename__ = "chunks"
    __table_args__ = _NO_ID_REUSE

    id: Optional[int] = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="documents.id", index=True)
    position: int
    page: Optional[int] = None
    text: str


class AuditEvent(SQLModel, table=True):
    """Append-only compliance log. No foreign key, so entries outlive takedowns."""

    __tablename__ = "audit_log"
    __table_args__ = _NO_ID_REUSE

    id: Optional[int] = Field(default=None, primary_key=True)
    action: str = Field(index=True)
    document_id: Optional[int] = Field(default=None, index=True)
    details: str = ""
    timestamp: datetime = Field(default_factory=utcnow)


def engine_args(url: str) -> Tuple[str, Dict[str, Any]]:
    """Translate a DATABASE_URL into SQLAlchemy create_engine arguments."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+pg8000://" + url[len("postgresql://"):]

    if url.startswith("postgresql+pg8000://"):
        parts = urlsplit(url)
        query = parse_qsl(parts.query)
        sslmode = dict(query).get("sslmode")
        # libpq-only options that pg8000 does not understand
        query = [(k, v) for k, v in query if k not in {"sslmode", "channel_binding"}]
        url = urlunsplit(parts._replace(query=urlencode(query)))
        connect_args: Dict[str, Any] = {}
        if sslmode not in (None, "disable", "allow", "prefer") or "neon.tech" in parts.netloc:
            connect_args["ssl_context"] = ssl.create_default_context()
        # Serverless functions should not hold idle connections.
        return url, {"connect_args": connect_args, "poolclass": NullPool}

    if url.startswith("sqlite:///"):
        db_path = url[len("sqlite:///"):]
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        return url, {"connect_args": {"check_same_thread": False}}

    return url, {}


@lru_cache(maxsize=1)
def get_engine():
    url, kwargs = engine_args(settings.database_url)
    return create_engine(url, pool_pre_ping=True, **kwargs)


def init_db() -> None:
    SQLModel.metadata.create_all(get_engine())


def new_session() -> Session:
    return Session(get_engine())
