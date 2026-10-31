import pytest
from src.grounded.index.takedown import TakedownManager
from src.grounded.models.document import Document
from src.grounded.models.chunk import Chunk
from src.grounded.models.audit import AuditEvent

@pytest.fixture
def takedown_manager():
    return TakedownManager()

@pytest.fixture
def sample_document():
    return Document(
        id=1,
        title="Sample Document",
        source_url="http://example.com/sample",
        owner="Sample Owner",
        licence="CC-BY-4.0",
        jurisdiction="US",
        ingested_at="2023-01-01"
    )

@pytest.fixture
def sample_chunk(sample_document):
    return Chunk(
        id=1,
        document_id=sample_document.id,
        text="This is a sample chunk of text from the document.",
        start_index=0,
        end_index=50
    )

def test_takedown_document(takedown_manager, sample_document, sample_chunk):
    takedown_manager.add_document(sample_document)
    takedown_manager.add_chunk(sample_chunk)

    takedown_manager.takedown_document(sample_document.id)

    assert sample_document.id not in takedown_manager.documents
    assert sample_chunk.id not in takedown_manager.chunks
    assert sample_chunk.id not in takedown_manager.vector_store

def test_audit_log_on_takedown(takedown_manager, sample_document, sample_chunk):
    takedown_manager.add_document(sample_document)
    takedown_manager.add_chunk(sample_chunk)

    takedown_manager.takedown_document(sample_document.id)

    audit_events = takedown_manager.get_audit_log()
    assert any(event.action == "takedown" and event.document_id == sample_document.id for event in audit_events)

def test_takedown_nonexistent_document(takedown_manager):
    result = takedown_manager.takedown_document(999)  # Nonexistent ID
    assert result is False  # Expecting failure on takedown of a non-existent document

def test_takedown_removes_all_associated_data(takedown_manager, sample_document, sample_chunk):
    takedown_manager.add_document(sample_document)
    takedown_manager.add_chunk(sample_chunk)

    takedown_manager.takedown_document(sample_document.id)

    assert sample_document.id not in takedown_manager.documents
    assert sample_chunk.id not in takedown_manager.chunks
    assert not takedown_manager.has_chunk(sample_chunk.id)  # Ensure chunk is fully removed