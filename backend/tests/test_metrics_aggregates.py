from app.models.conversation import Conversation, Message
from app.models.feedback import Feedback
from app.models.observability import QueryLog


def auth_headers(client, email="metrics@test.com"):
    client.post("/api/auth/register", json={"email": email, "password": "mypassword123"})
    login = client.post("/api/auth/login", data={"username": email, "password": "mypassword123"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}, login


def current_user_id(client, headers):
    return client.get("/api/auth/me", headers=headers).json()["id"]


def test_metrics_with_no_activity_are_all_zero(client):
    headers, _ = auth_headers(client)
    metrics = client.get("/api/metrics", headers=headers).json()
    assert metrics["total_questions"] == 0
    assert metrics["average_response_time_sec"] == 0.0
    assert metrics["total_tokens_used"] == 0
    assert metrics["helpfulness_rating_percent"] == 0.0
    assert metrics["error_rate_percent"] == 0.0


def test_metrics_aggregate_latency_cost_errors_and_feedback(client, db_session):
    headers, _ = auth_headers(client, "metrics2@test.com")
    user_id = current_user_id(client, headers)

    db_session.add_all([
        QueryLog(user_id=user_id, question="a", retrieval_latency=0.2, total_latency=1.0, tokens_used=100, estimated_cost=0.001),
        QueryLog(user_id=user_id, question="b", retrieval_latency=0.4, total_latency=2.0, tokens_used=300, estimated_cost=0.003),
        QueryLog(user_id=user_id, question="c", retrieval_latency=0.3, total_latency=3.0, tokens_used=0, estimated_cost=0.0, errors="timeout"),
        QueryLog(user_id=user_id, question="d", retrieval_latency=0.3, total_latency=2.0, tokens_used=0, estimated_cost=0.0),
    ])
    conversation = Conversation(user_id=user_id, title="t")
    db_session.add(conversation)
    db_session.commit()
    message = Message(conversation_id=conversation.id, role="assistant", content="hi")
    db_session.add(message)
    db_session.commit()
    db_session.add_all([
        Feedback(message_id=message.id, user_id=user_id, rating=1),
        Feedback(message_id=message.id, user_id=user_id, rating=1),
        Feedback(message_id=message.id, user_id=user_id, rating=1),
        Feedback(message_id=message.id, user_id=user_id, rating=-1),
    ])
    db_session.commit()

    metrics = client.get("/api/metrics", headers=headers).json()

    assert metrics["total_questions"] == 4
    assert metrics["average_response_time_sec"] == 2.0
    assert metrics["average_retrieval_time_sec"] == 0.3
    assert metrics["total_tokens_used"] == 400
    assert metrics["total_estimated_cost_usd"] == 0.004
    assert metrics["total_feedback_submissions"] == 4
    assert metrics["helpfulness_rating_percent"] == 75.0
    assert metrics["error_rate_percent"] == 25.0


def test_metrics_require_authentication(client):
    assert client.get("/api/metrics").status_code == 401
