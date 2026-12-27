from fastapi.testclient import TestClient

from atlas.api.deps import DocumentStore, get_rag_service, get_store
from atlas.api.main import app
from atlas.ingest.schema import CorpusRecord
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
