import pytest
from src.grounded.ingestion.chunker import chunk_text

def test_chunk_text():
    # Test case 1: Basic chunking
    text = "This is a simple test to check the chunking functionality."
    expected_chunks = [
        "This is a simple test to check the chunking functionality."
    ]
    chunks = chunk_text(text, max_length=800, overlap=120)
    assert chunks == expected_chunks

    # Test case 2: Chunking with overlap
    text = "This is a test. This is another test. This is yet another test."
    expected_chunks = [
        "This is a test. This is another test.",
        "another test. This is yet another test."
    ]
    chunks = chunk_text(text, max_length=800, overlap=120)
    assert chunks == expected_chunks

    # Test case 3: Empty text
    text = ""
    expected_chunks = []
    chunks = chunk_text(text, max_length=800, overlap=120)
    assert chunks == expected_chunks

    # Test case 4: Text shorter than max_length
    text = "Short text."
    expected_chunks = ["Short text."]
    chunks = chunk_text(text, max_length=800, overlap=120)
    assert chunks == expected_chunks

    # Test case 5: Long text with no overlap
    text = "This is a long text that should be chunked into smaller pieces without any overlap."
    expected_chunks = [
        "This is a long text that should be chunked into smaller pieces without any overlap."
    ]
    chunks = chunk_text(text, max_length=800, overlap=0)
    assert chunks == expected_chunks

    # Test case 6: Long text with specified overlap
    text = "This is a long text that should be chunked into smaller pieces. Each piece should have some overlap."
    expected_chunks = [
        "This is a long text that should be chunked into smaller pieces. Each piece should have some overlap."
    ]
    chunks = chunk_text(text, max_length=800, overlap=50)
    assert chunks == expected_chunks

if __name__ == "__main__":
    pytest.main()