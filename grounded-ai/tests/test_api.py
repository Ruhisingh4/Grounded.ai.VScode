import io
import zipfile
from xml.sax.saxutils import escape


def _docx_bytes(text: str) -> bytes:
    """A minimal valid .docx with one paragraph."""
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body><w:p><w:r><w:t>{escape(text)}</w:t></w:r></w:p></w:body></w:document>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", document_xml)
    return buffer.getvalue()


def _upload(client, filename, content, **meta):
    data = {"title": "Untitled", "licence": "CC-BY-4.0", "jurisdiction": "US", **meta}
    return client.post("/api/documents", files={"file": (filename, content)}, data=data)


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_sample_corpus_is_seeded(client):
    titles = [d["title"] for d in client.get("/api/documents").json()]
    assert "17 U.S.C. § 107 (Fair use)" in titles
    assert len(titles) >= 6


def test_ask_returns_answer_with_citations_and_compliance(client):
    response = client.post("/api/ask", json={"question": "What are the four fair use factors?"})
    assert response.status_code == 200
    body = response.json()
    assert "[1]" in body["answer"] or "[2]" in body["answer"]
    assert body["citations"], body
    assert all(c["licence"] for c in body["citations"])
    compliance = body["compliance"]
    assert compliance["jurisdiction"] == "US"
    assert compliance["generation_mode"] == "extractive"
    assert compliance["quote_limit"] == 25
    assert 0 <= compliance["overlap_pct"] <= 100


def test_upload_txt_and_docx_then_ask(client):
    txt = _upload(
        client, "otters.txt", b"Sea otters use rocks as tools to crack open shellfish.", title="Otter facts"
    )
    assert txt.status_code == 201, txt.text
    assert txt.json()["chunk_count"] == 1

    word = _upload(
        client, "beavers.docx", _docx_bytes("Beavers build dams from branches and mud."), title="Beaver facts"
    )
    assert word.status_code == 201, word.text

    body = client.post("/api/ask", json={"question": "Which animal uses rocks as tools?"}).json()
    assert "Otter facts" in [c["title"] for c in body["citations"]]


def test_india_mode_excludes_unknown_licences(client):
    _upload(
        client,
        "axolotl.txt",
        b"Axolotls regenerate entire limbs after injury.",
        title="Axolotl notes",
        licence="Unknown",
    )

    us = client.post(
        "/api/ask", json={"question": "Which animal regenerates limbs?", "jurisdiction": "US"}
    ).json()
    assert "Axolotl notes" in [c["title"] for c in us["citations"]]

    india = client.post(
        "/api/ask", json={"question": "Which animal regenerates limbs?", "jurisdiction": "IN"}
    ).json()
    assert "Axolotl notes" not in [c["title"] for c in india["citations"]]
    assert "Axolotl notes" in india["compliance"]["excluded_docs"]
    assert india["compliance"]["quote_limit"] == 15


def test_upload_rejects_unsupported_files_and_bad_metadata(client):
    assert _upload(client, "image.png", b"\x89PNG").status_code == 415
    assert _upload(client, "a.txt", b"text", jurisdiction="UK").status_code == 422
    assert _upload(client, "empty.txt", b"   ").status_code == 422


def test_ask_validates_input(client):
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
    assert client.post("/api/ask", json={"question": "x", "jurisdiction": "UK"}).status_code == 422


def test_takedown_endpoint(client):
    doc_id = _upload(
        client, "narwhal.txt", b"Narwhal tusks are elongated teeth.", title="Narwhal notes"
    ).json()["id"]

    response = client.delete(f"/api/documents/{doc_id}", params={"reason": "test"})
    assert response.status_code == 200
    assert response.json() == {"document_id": doc_id, "deleted": True}
    assert client.get(f"/api/documents/{doc_id}").status_code == 404
    assert client.delete(f"/api/documents/{doc_id}").status_code == 404

    body = client.post("/api/ask", json={"question": "What are narwhal tusks?"}).json()
    assert "Narwhal notes" not in [c["title"] for c in body["citations"]]


def test_audit_log_and_compliance_report(client):
    client.post("/api/ask", json={"question": "What is CC0?"})
    actions = {e["action"] for e in client.get("/api/audit").json()}
    assert {"ingest", "query"} <= actions

    report = client.get("/api/audit/report").json()
    assert report["total_queries"] >= 1
    assert any(d["times_cited"] > 0 for d in report["documents"])
    assert "Public Domain" in report["licence_breakdown"]


def test_stats(client):
    stats = client.get("/api/stats").json()
    assert stats["database"] == "sqlite"
    assert stats["documents"] >= 6


def test_ui_is_served_locally(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Grounded.ai" in response.text
