from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional

class Document(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    source_url: str
    owner: str
    licence: str
    jurisdiction: str
    ingested_at: datetime = Field(default_factory=datetime.utcnow)

class Chunk(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id")
    text: str
    chunk_id: int
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Audit(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    action: str
    document_id: Optional[int] = Field(default=None, foreign_key="document.id")
    chunk_id: Optional[int] = Field(default=None, foreign_key="chunk.id")
    timestamp: datetime = Field(default_factory=datetime.utcnow)