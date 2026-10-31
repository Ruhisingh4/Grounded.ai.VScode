from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class DocumentBase(BaseModel):
    title: str
    source_url: str
    owner: str
    licence: str
    jurisdiction: str
    ingested_at: datetime

class DocumentCreate(DocumentBase):
    pass

class Document(DocumentBase):
    id: int

    class Config:
        orm_mode = True

class ChunkBase(BaseModel):
    text: str
    document_id: int
    chunk_id: int
    created_at: datetime

class ChunkCreate(ChunkBase):
    pass

class Chunk(ChunkBase):
    id: int

    class Config:
        orm_mode = True

class ComplianceReport(BaseModel):
    sources: List[str]
    licences: List[str]
    overlap_pct: float
    trimmed_quotes: List[str]
    excluded_docs: List[int]