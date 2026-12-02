from sqlmodel import select

from grounded.index.takedown import list_takedowns, takedown_document
from grounded.index.vector_store import BM25Index
from grounded.ingestion.pipeline import ingest_file
from grounded.ingestion.provenance import Provenance
from grounded.models.db import Chunk, Document


def _ingest(session, text=b"Quokka habitats on Rottnest Island are protected by local rules."):
    return ingest_file(session, "quokka.txt", text, Provenance(title="Quokka notes", licence="CC0-1.0"))


def test_takedown_removes_document_chunks_and_index_entries(session):
    doc = _ingest(session)
    index = BM25Index()
    index.sync(session)
    assert index.search("quokka habitats")

    assert takedown_document(session, doc.id, reason="DMCA notice") is True

    assert session.get(Document, doc.id) is None
    assert session.exec(select(Chunk).where(Chunk.document_id == doc.id)).all() == []
    index.sync(session)
    assert index.search("quokka habitats") == []


def test_takedown_is_audited(session):
    doc = _ingest(session)
    takedown_document(session, doc.id, reason="rights holder request")
    events = [e for e in list_takedowns(session) if e.document_id == doc.id]
    assert len(events) == 1
    assert "rights holder request" in events[0].details
    assert "Quokka notes" in events[0].details


def test_takedown_of_missing_document_returns_false(session):
    assert takedown_document(session, 999_999) is False
