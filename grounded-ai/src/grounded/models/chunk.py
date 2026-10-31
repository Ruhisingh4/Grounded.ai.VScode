from sqlmodel import Field, SQLModel
from typing import Optional

class Chunk(SQLModel, table=True):
    """Represents a text chunk extracted from a document."""
    
    id: Optional[int] = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id")
    text: str = Field(..., description="The text content of the chunk.")
    chunk_id: str = Field(..., description="Unique identifier for the chunk.")
    created_at: str = Field(..., description="Timestamp when the chunk was created.")
    provenance: str = Field(..., description="Provenance information for the chunk.")