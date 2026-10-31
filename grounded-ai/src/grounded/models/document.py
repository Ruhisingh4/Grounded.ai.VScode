from sqlmodel import Field, SQLModel
from typing import Optional

class Document(SQLModel, table=True):
    """Represents a document in the database."""
    
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    source_url: str
    owner: str
    license: str
    jurisdiction: str
    ingested_at: str  # Consider using a datetime type for better handling
    chunk_count: int = Field(default=0)  # Number of chunks associated with this document

    def __repr__(self):
        return f"<Document(title={self.title}, owner={self.owner}, license={self.license})>"