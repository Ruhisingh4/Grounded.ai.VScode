"""Request and response schemas for the HTTP API."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Jurisdiction = Literal["US", "IN"]


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    source_url: str
    owner: str
    licence: str
    jurisdiction: str
    filename: str
    ingested_at: datetime
    chunk_count: int


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    jurisdiction: Optional[Jurisdiction] = None
    top_k: Optional[int] = Field(default=None, ge=1, le=20)


class Citation(BaseModel):
    index: int
    document_id: int
    title: str
    owner: str
    licence: str
    source_url: str
    page: Optional[int] = None


class ComplianceInfo(BaseModel):
    jurisdiction: str
    generation_mode: str
    sources: List[str]
    licences: List[str]
    overlap_pct: float
    overlap_limit: float
    within_overlap_limit: bool
    quote_limit: int
    trimmed_quotes: List[str]
    excluded_docs: List[str]


class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation]
    compliance: ComplianceInfo


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    document_id: Optional[int]
    details: str
    timestamp: datetime


class TakedownResponse(BaseModel):
    document_id: int
    deleted: bool
