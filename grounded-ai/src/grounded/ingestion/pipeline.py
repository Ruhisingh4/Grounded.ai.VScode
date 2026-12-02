"""Ingestion: file -> text -> chunks -> database rows, with an audit entry."""

from pathlib import Path
from typing import Optional

from sqlmodel import Session, select

from grounded.compliance.audit_log import log_event
from grounded.config import SAMPLE_CORPUS_DIR, settings
from grounded.ingestion.chunker import chunk_pages
from grounded.ingestion.loaders import Pages, extract_pages, load_licences
from grounded.ingestion.provenance import Provenance
from grounded.models.db import Chunk, Document


def ingest_pages(session: Session, pages: Pages, meta: Provenance, filename: str = "") -> Document:
    chunks = chunk_pages(pages, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise ValueError("No extractable text found in the document")

    document = Document(**meta.to_dict(), filename=filename, chunk_count=len(chunks))
    session.add(document)
    session.flush()  # assigns document.id
    for position, (page, text) in enumerate(chunks):
        session.add(Chunk(document_id=document.id, position=position, page=page, text=text))
    log_event(
        session,
        "ingest",
        document.id,
        {"title": meta.title, "licence": meta.licence, "chunks": len(chunks), "filename": filename},
    )
    session.commit()
    session.refresh(document)
    return document


def ingest_file(session: Session, filename: str, data: bytes, meta: Provenance) -> Document:
    return ingest_pages(session, extract_pages(filename, data), meta, filename=filename)


def seed_sample_corpus(session: Session, corpus_dir: Optional[Path] = None) -> int:
    """Ingest the bundled sample documents that are not in the database yet."""
    corpus_dir = Path(corpus_dir or SAMPLE_CORPUS_DIR)
    manifest = corpus_dir / "licences.csv"
    if not manifest.exists():
        return 0
    added = 0
    for filename, row in load_licences(manifest).items():
        path = corpus_dir / filename
        if not path.exists():
            continue
        exists = session.exec(
            select(Document.id).where(Document.filename == filename, Document.title == row["title"])
        ).first()
        if exists is None:
            ingest_file(session, filename, path.read_bytes(), Provenance.from_mapping(row))
            added += 1
    return added
