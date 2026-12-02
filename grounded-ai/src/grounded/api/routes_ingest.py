"""Document library: upload with licence metadata, list, inspect."""

from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlmodel import Session, select

from grounded.api.deps import get_session
from grounded.config import settings
from grounded.ingestion.loaders import UnsupportedFileType
from grounded.ingestion.pipeline import ingest_file
from grounded.ingestion.provenance import Provenance
from grounded.models.db import Document
from grounded.models.schemas import DocumentOut

router = APIRouter(tags=["documents"])


@router.post("/documents", response_model=DocumentOut, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(""),
    owner: str = Form(""),
    licence: str = Form("Unknown"),
    jurisdiction: str = Form("US"),
    source_url: str = Form(""),
    session: Session = Depends(get_session),
):
    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File is larger than {settings.max_upload_mb:g} MB")
    filename = file.filename or "upload.txt"
    try:
        meta = Provenance(
            title=title or filename.rsplit(".", 1)[0],
            owner=owner,
            licence=licence,
            jurisdiction=jurisdiction,
            source_url=source_url,
        )
        return ingest_file(session, filename, data, meta)
    except UnsupportedFileType as exc:
        raise HTTPException(415, str(exc))
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get("/documents", response_model=List[DocumentOut])
def list_documents(session: Session = Depends(get_session)):
    return session.exec(select(Document).order_by(Document.id)).all()


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, session: Session = Depends(get_session)):
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(404, "Document not found")
    return document
