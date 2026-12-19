
from collections.abc import AsyncIterator

from fastapi.testclient import TestClient

from atlas.api.deps import get_llm_service
from atlas.api.main import app


class FakeStreamingLLM:
    """Deterministic LLM service for chat streaming tests."""

    async def stream(
        self,
        prompt: str,
        max_tokens: int = 1000,
    ) -> AsyncIterator[str]:
        assert "Test question" in prompt
        assert max_tokens == 1000

        yield "Hello "
        yield "from Atlas."


def test_chat_stream_returns_status_tokens_and_done() -> None:
    fake_service = FakeStreamingLLM()
    app.dependency_overrides[get_llm_service] = lambda: fake_service

    try:
        with TestClient(app) as client:
            response = client.post(
                "/chat/stream",
                json={"message": "Test question"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    body = response.text

    assert 'event: status' in body
    assert '"message": "Generating response..."' in body

    assert 'event: token' in body
    assert '"text": "Hello "' in body
    assert '"text": "from Atlas."' in body

    assert 'event: done' in body
    assert '"message": "Completed"' in body


def test_chat_stream_rejects_empty_message() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/chat/stream",
            json={"message": ""},
        )

    assert response.status_code == 422


def test_chat_stream_rejects_missing_message() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/chat/stream",
            json={},
        )

    assert response.status_code == 422


def test_chat_stream_returns_error_event_when_llm_fails() -> None:
    class FailingStreamingLLM:
        async def stream(
            self,
            prompt: str,
            max_tokens: int = 1000,
        ) -> AsyncIterator[str]:
            raise RuntimeError("Simulated LLM failure")
            yield ""  # Makes this an async generator.

    app.dependency_overrides[get_llm_service] = (
        lambda: FailingStreamingLLM()
    )

    try:
        with TestClient(app) as client:
            response = client.post(
                "/chat/stream",
                json={"message": "Test question"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert "event: status" in response.text
    assert "event: error" in response.text
    assert "Unable to generate response. Please try again." in response.text
