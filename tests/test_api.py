import os

os.environ["DATABASE_URL"] = "sqlite:///./database/test_assistant.db"
os.environ["AI_PROVIDER"] = "mock"

from fastapi.testclient import TestClient

from backend.database.session import Base, engine
from backend.main import app


Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_persists_conversation():
    response = client.post("/api/v1/chat/messages", json={"message": "Remember that I like dark mode"})
    assert response.status_code == 200
    body = response.json()
    assert body["assistant_message"]["role"] == "assistant"
    conversation = client.get(f"/api/v1/chat/conversations/{body['conversation_id']}")
    assert conversation.status_code == 200
    assert len(conversation.json()["messages"]) == 2


def test_chat_rejects_empty_message():
    response = client.post("/api/v1/chat/messages", json={"message": ""})
    assert response.status_code == 422
