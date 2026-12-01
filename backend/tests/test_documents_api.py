from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.chunk import DocumentChunk
from app.models.document import Document
from app.models.user import User
from app.services.ingestion import ingest_document_task


def _auth_headers(client: TestClient, email: str) -> dict:
    client.post("/api/auth/register", json={"email": email, "password": "mysecretpassword"})
    token = client.post(
        "/api/auth/login", data={"username": email, "password": "mysecretpassword"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _add_document(db: Session, email: str, filename: str, text: bytes) -> Document:
    user = db.query(User).filter(User.email == email).first()
    doc = Document(
        user_id=user.id, filename=filename, file_type="txt", file_size=len(text), processing_status="UPLOADED"
    )
    db.add(doc)
    db.commit()
    ingest_document_task(db, doc.id, text)
    return doc


def test_list_only_returns_own_documents(client: TestClient, db_session: Session):
    owner = _auth_headers(client, "docs-owner@test.com")
    other = _auth_headers(client, "docs-other@test.com")
    doc = _add_document(db_session, "docs-owner@test.com", "owner_notes.txt", b"Quarterly planning notes.")

    listed = client.get("/api/documents", headers=owner).json()
    assert [d["id"] for d in listed] == [doc.id]
    assert client.get("/api/documents", headers=other).json() == []


def test_get_document_enforces_ownership(client: TestClient, db_session: Session):
    owner = _auth_headers(client, "docs-get-owner@test.com")
    other = _auth_headers(client, "docs-get-other@test.com")
    doc = _add_document(db_session, "docs-get-owner@test.com", "policy.txt", b"Expense policy text.")

    ok = client.get(f"/api/documents/{doc.id}", headers=owner)
    assert ok.status_code == 200
    assert ok.json()["filename"] == "policy.txt"
    assert client.get(f"/api/documents/{doc.id}", headers=other).status_code == 403
    assert client.get("/api/documents/999999", headers=owner).status_code == 404


def test_delete_document_removes_its_chunks(client: TestClient, db_session: Session):
    owner = _auth_headers(client, "docs-del-owner@test.com")
    doc = _add_document(db_session, "docs-del-owner@test.com", "handbook.txt", b"Employee handbook content. " * 20)
    doc_id = doc.id
    assert db_session.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id).count() > 0

    assert client.delete(f"/api/documents/{doc_id}", headers=owner).status_code == 204
    assert db_session.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id).count() == 0
    assert client.get(f"/api/documents/{doc_id}", headers=owner).status_code == 404


def test_delete_document_enforces_ownership(client: TestClient, db_session: Session):
    owner = _auth_headers(client, "docs-del2-owner@test.com")
    other = _auth_headers(client, "docs-del2-other@test.com")
    doc = _add_document(db_session, "docs-del2-owner@test.com", "keep.txt", b"Do not delete me.")

    assert client.delete(f"/api/documents/{doc.id}", headers=other).status_code == 403
    assert client.delete("/api/documents/999999", headers=other).status_code == 404
    assert client.get(f"/api/documents/{doc.id}", headers=owner).status_code == 200
