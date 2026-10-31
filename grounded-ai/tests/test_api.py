from fastapi.testclient import TestClient
from src.grounded.api.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_post_documents():
    # Assuming a sample document and metadata for testing
    document_data = {
        "file": ("test_document.pdf", open("tests/test_document.pdf", "rb")),
        "title": "Test Document",
        "source_url": "http://example.com/test",
        "owner": "Test Owner",
        "license": "CC-BY-4.0",
        "jurisdiction": "US"
    }
    
    response = client.post("/documents", files=document_data)
    assert response.status_code == 200
    assert "document" in response.json()
    assert "chunk_count" in response.json()

def test_delete_documents():
    # Assuming a document ID to delete
    document_id = 1  # Replace with a valid document ID for testing
    response = client.delete(f"/documents/{document_id}")
    assert response.status_code == 204

def test_post_ask():
    question_data = {
        "question": "What is the purpose of the project?",
        "jurisdiction": "US",
        "top_k": 5
    }
    
    response = client.post("/ask", json=question_data)
    assert response.status_code == 200
    assert "answer" in response.json()
    assert "citations" in response.json()
    assert "compliance" in response.json()