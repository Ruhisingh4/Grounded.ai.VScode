"""Request and response schemas for the HTTP API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Jurisdiction = Literal["US", "IN"]
RetrievalMode = Literal["bm25", "semantic", "hybrid"]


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
    jurisdiction: Jurisdiction | None = None
    top_k: int | None = Field(default=None, ge=1, le=20)
    mode: RetrievalMode = "hybrid"


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    jurisdiction: Jurisdiction = "US"
    top_k: int = Field(default=5, ge=1, le=20)
    mode: RetrievalMode = "hybrid"


class EvalCaseRequest(BaseModel):
    index: int = Field(ge=0)
    mode: RetrievalMode = "hybrid"
    k: int = Field(default=5, ge=1, le=10)


class Citation(BaseModel):
    index: int
    document_id: int
    title: str
    owner: str
    licence: str
    source_url: str
    page: int | None = None


class ComplianceInfo(BaseModel):
    jurisdiction: str
    generation_mode: str
    sources: list[str]
    licences: list[str]
    overlap_pct: float
    overlap_limit: float
    within_overlap_limit: bool
    quote_limit: int
    trimmed_quotes: list[str]
    excluded_docs: list[str]


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    compliance: ComplianceInfo
    trace: dict | None = None


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    document_id: int | None
    details: str
    timestamp: datetime


class TakedownResponse(BaseModel):
    document_id: int
    deleted: bool
