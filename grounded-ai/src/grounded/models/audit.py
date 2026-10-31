from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from .db import Base

class AuditEvent(Base):
    __tablename__ = 'audit_events'

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=True)
    chunk_id = Column(Integer, ForeignKey('chunks.id'), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user_id = Column(String, index=True)  # Assuming user identification is a string

    document = relationship("Document", back_populates="audit_events")
    chunk = relationship("Chunk", back_populates="audit_events")

    def __repr__(self):
        return f"<AuditEvent(action={self.action}, document_id={self.document_id}, chunk_id={self.chunk_id}, timestamp={self.timestamp})>"