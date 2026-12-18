from fastapi.testclient import TestClient
from javed_ai.api import create_app
from javed_ai.assistant import Assistant
from javed_ai.config import Settings
from javed_ai.memory import MemoryStore


class FakeProvider:
    async def complete(self, messages):
        return f"echo: {messages[-1]['content']}"

    async def stream(self, messages):
        yield "hello"
        yield " world"


def settings(**overrides):
    values = {
        "provider": "openai",
        "api_key": "",
        "model": "test",
        "base_url": None,
        "sqlite_path": None,
        "host": "127.0.0.1",
        "port": 8000,
        "rate_limit": 60,
        "rate_window_seconds": 60,
        "max_message_chars": 50,
        "max_history_messages": 10,
        "cors_origins": (),
    }
    values.update(overrides)
    return Settings(**values)


def client(config=None):
    assistant = Assistant(FakeProvider(), MemoryStore())
    return TestClient(create_app(config or settings(), assistant))


def test_chat_returns_session_and_reply():
    response = client().post("/chat", json={"message": "hi", "language": "ur"})
    assert response.status_code == 200
    assert response.json()["reply"] == "echo: hi"
    assert response.json()["session_id"]


def test_chat_validates_message_length():
    response = client().post("/chat", json={"message": "x" * 51})
    assert response.status_code == 413


def test_stream_emits_tokens_and_done_event():
    response = client().post("/chat/stream", json={"message": "hello"})
    assert response.status_code == 200
    assert "event: token" in response.text
    assert '"text": " world"' in response.text
    assert "event: done" in response.text
