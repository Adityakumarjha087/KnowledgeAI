from fastapi.testclient import TestClient


def _auth_headers(client: TestClient, email: str) -> dict:
    client.post("/api/auth/register", json={"email": email, "password": "mysecretpassword"})
    token = client.post(
        "/api/auth/login", data={"username": email, "password": "mysecretpassword"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _start_conversation(client: TestClient, headers: dict, message: str) -> int:
    assert client.post("/api/chat", json={"message": message}, headers=headers).status_code == 200
    conversations = client.get("/api/conversations", headers=headers).json()
    assert conversations
    return conversations[0]["id"]


def test_conversations_require_authentication(client: TestClient):
    assert client.get("/api/conversations").status_code == 401


def test_list_and_read_own_conversation(client: TestClient):
    headers = _auth_headers(client, "conv-read@test.com")
    conv_id = _start_conversation(client, headers, "What is the leave policy?")

    detail = client.get(f"/api/conversations/{conv_id}", headers=headers)
    assert detail.status_code == 200
    roles = [m["role"] for m in detail.json()["messages"]]
    assert roles == ["user", "assistant"]


def test_rename_conversation(client: TestClient):
    headers = _auth_headers(client, "conv-rename@test.com")
    conv_id = _start_conversation(client, headers, "Tell me about onboarding")

    renamed = client.put(
        f"/api/conversations/{conv_id}", json={"title": "Onboarding notes"}, headers=headers
    )
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Onboarding notes"

    empty = client.put(f"/api/conversations/{conv_id}", json={"title": ""}, headers=headers)
    assert empty.status_code == 422


def test_delete_conversation_then_it_is_gone(client: TestClient):
    headers = _auth_headers(client, "conv-delete@test.com")
    conv_id = _start_conversation(client, headers, "Something to delete")

    assert client.delete(f"/api/conversations/{conv_id}", headers=headers).status_code == 204
    assert client.get(f"/api/conversations/{conv_id}", headers=headers).status_code == 404
    assert client.delete(f"/api/conversations/{conv_id}", headers=headers).status_code == 404


def test_other_users_cannot_touch_a_conversation(client: TestClient):
    owner = _auth_headers(client, "conv-owner@test.com")
    other = _auth_headers(client, "conv-other@test.com")
    conv_id = _start_conversation(client, owner, "Private question")
    url = f"/api/conversations/{conv_id}"

    assert client.get(url, headers=other).status_code == 403
    assert client.put(url, json={"title": "Hijacked"}, headers=other).status_code == 403
    assert client.delete(url, headers=other).status_code == 403
    assert client.get("/api/conversations", headers=other).json() == []
    assert client.get(url, headers=owner).status_code == 200
