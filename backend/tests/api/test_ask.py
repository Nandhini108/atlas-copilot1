from collections.abc import AsyncIterator
from uuid import UUID

from fastapi.testclient import TestClient

from atlas.api.deps import (
    DocumentStore,
    get_conversation_memory,
    get_rag_service,
    get_store,
)
from atlas.api.main import app
from atlas.ingest.schema import CorpusRecord
from atlas.rag.memory import ConversationMemory, ConversationTurn
from atlas.rag.schemas import AskResult, Citation


class FakeRagService:
    async def ask(
        self,
        question: str,
        records: list[CorpusRecord],
        top_k: int,
        source: str | None,
        kind: str | None,
        metadata_filters: dict[str, str],
    ) -> AskResult:
        assert question == "How do I connect to VPN?"
        assert len(records) == 1
        assert top_k == 3
        assert source == "markdown"
        assert metadata_filters == {"owner": "IT"}

        return AskResult(
            answer="Use the VPN client. [1]",
            no_answer=False,
            citations=[
                Citation(
                    number=1,
                    document_id="kb:vpn#1",
                    title="VPN guide",
                    source="markdown",
                    excerpt="Use the Atlas VPN client.",
                    score=0.91,
                )
            ],
        )


def test_ask_returns_answer_and_citations() -> None:
    store = DocumentStore()
    store.add(
        CorpusRecord(
            id="kb:vpn#1",
            source="markdown",
            kind="document",
            title="VPN guide",
            text="Use the Atlas VPN client.",
            metadata={"owner": "IT"},
        )
    )
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_rag_service] = FakeRagService

    try:
        with TestClient(app) as client:
            response = client.post(
                "/ask",
                json={
                    "question": "How do I connect to VPN?",
                    "top_k": 3,
                    "source": "markdown",
                    "metadata_filters": {"owner": "IT"},
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "Use the VPN client. [1]"
    assert body["no_answer"] is False
    assert body["citations"][0]["document_id"] == "kb:vpn#1"


def test_ask_rejects_invalid_metadata_filter() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/ask",
            json={
                "question": "How do I connect to VPN?",
                "metadata_filters": {"bad field": "IT"},
            },
        )

    assert response.status_code == 422


def test_ask_stream_returns_tokens_sources_and_remembers_conversation() -> None:
    class FakeStreamingRagService:
        histories: list[list[ConversationTurn]] = []

        async def prepare_stream(
            self,
            history: list[ConversationTurn],
            **kwargs: object,
        ) -> dict[str, object]:
            self.histories.append(history)
            return {
                "citations": [
                    Citation(
                        number=1,
                        document_id="kb:vpn#1",
                        title="VPN guide",
                        source="markdown",
                        excerpt="Use the Atlas VPN client.",
                        score=0.91,
                    )
                ]
            }

        async def stream_answer(
            self,
            context: dict[str, object],
        ) -> AsyncIterator[str]:
            assert context["citations"]
            yield "Use the VPN client. [1]"

    conversation_id = UUID("0e8a7b48-279a-42db-8020-ea2a3e6f180f")
    memory = ConversationMemory()
    fake_service = FakeStreamingRagService()
    store = DocumentStore()
    app.dependency_overrides[get_rag_service] = lambda: fake_service
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_conversation_memory] = lambda: memory

    try:
        with TestClient(app) as client:
            first = client.post(
                "/ask/stream",
                json={
                    "question": "How do I connect to VPN?",
                    "conversation_id": str(conversation_id),
                },
            )
            client.post(
                "/ask/stream",
                json={
                    "question": "What did I just ask?",
                    "conversation_id": str(conversation_id),
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert first.status_code == 200
    assert first.headers["content-type"].startswith("text/event-stream")
    assert "event: sources" in first.text
    assert '"text": "Use the VPN client. [1]"' in first.text
    assert "event: done" in first.text
    assert fake_service.histories[0] == []
    assert len(fake_service.histories[1]) == 2
    assert fake_service.histories[1][0].content == "How do I connect to VPN?"


def test_ask_stream_rejects_invalid_conversation_id() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/ask/stream",
            json={
                "question": "How do I connect to VPN?",
                "conversation_id": "not-a-uuid",
            },
        )

    assert response.status_code == 422
