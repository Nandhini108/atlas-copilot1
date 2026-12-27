import re
from hashlib import sha256
from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from atlas.ingest.schema import CorpusRecord
from atlas.llm.fake import FakeLLM
from atlas.llm.service import LLMService
from atlas.rag.memory import ConversationTurn
from atlas.rag.schemas import AskResult
from atlas.rag.service import NO_ANSWER, RagService
from atlas.rag.store import ChromaVectorStore


class HashEmbedder:
    def __init__(self) -> None:
        self.calls = 0

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        vectors = []

        for text in texts:
            vector = [0.0] * 128

            for token in re.findall(r"[a-z0-9]+", text.casefold()):
                index = int(sha256(token.encode()).hexdigest()[:8], 16) % len(vector)
                vector[index] += 1.0

            vectors.append(vector)

        return vectors

    async def close(self) -> None:
        return None


@pytest.fixture
def records() -> list[CorpusRecord]:
    return [
        CorpusRecord(
            id="kb:vpn#1",
            source="markdown",
            kind="document",
            title="VPN access guide",
            text="To connect to the company VPN, use the Atlas Secure client.",
            metadata={"owner": "IT"},
        ),
        CorpusRecord(
            id="kb:email#1",
            source="markdown",
            kind="document",
            title="VPN troubleshooting",
            text="For VPN errors, contact the service desk.",
            metadata={"owner": "Support"},
        ),
    ]


def create_service(
    path: Path,
    embedder: HashEmbedder,
    structured_response: dict[str, object] | None = None,
    streaming_model: FakeListChatModel | None = None,
) -> RagService:
    llm_service = LLMService(
        provider=FakeLLM(
            structured_response=structured_response
            or {
                "answer": "Use the Atlas Secure client.",
                "citation_numbers": [1],
                "no_answer": False,
            }
        )
    )

    return RagService(
        vector_store=ChromaVectorStore(path),
        embedder=embedder,
        llm_service=llm_service,
        chunk_size=200,
        chunk_overlap=20,
        streaming_model=streaming_model,
    )


@pytest.mark.asyncio
async def test_ask_returns_grounded_citations_and_applies_metadata_filters(
    tmp_path: Path,
    records: list[CorpusRecord],
) -> None:
    embedder = HashEmbedder()
    service = create_service(tmp_path / "chroma", embedder)

    result = await service.ask(
        question="How do I connect to VPN?",
        records=records,
        source="markdown",
        metadata_filters={"owner": "IT"},
    )

    assert result.no_answer is False
    assert result.answer.endswith("[1]")
    assert len(result.citations) == 1
    assert result.citations[0].document_id == "kb:vpn#1"
    assert result.citations[0].source == "markdown"
    assert result.citations[0].score >= 0.2

    initial_embedding_calls = embedder.calls
    await service.ask(
        question="How do I connect to VPN?",
        records=records,
        source="markdown",
    )
    assert embedder.calls == initial_embedding_calls + 1


@pytest.mark.asyncio
async def test_ask_removes_invalid_inline_citations(
    tmp_path: Path,
    records: list[CorpusRecord],
) -> None:
    service = create_service(
        tmp_path / "chroma",
        HashEmbedder(),
        structured_response={
            "answer": "Use the guide [99].",
            "citation_numbers": [1],
            "no_answer": False,
        },
    )

    result = await service.ask(
        question="How do I connect to VPN?",
        records=records,
        metadata_filters={"owner": "IT"},
    )

    assert result.answer == "Use the guide. [1]"
    assert len(result.citations) == 1


@pytest.mark.asyncio
async def test_ask_abstains_when_retrieval_has_no_relevant_sources(
    tmp_path: Path,
    records: list[CorpusRecord],
) -> None:
    service = create_service(tmp_path / "chroma", HashEmbedder())

    result = await service.ask(
        question="Explain quantum spacecraft propulsion.",
        records=records,
    )

    assert isinstance(result, AskResult)
    assert result.no_answer is True
    assert result.answer == NO_ANSWER
    assert result.citations == []


@pytest.mark.asyncio
async def test_lcel_stream_uses_retrieved_context_and_conversation_history(
    tmp_path: Path,
    records: list[CorpusRecord],
) -> None:
    service = create_service(
        tmp_path / "chroma",
        HashEmbedder(),
        streaming_model=FakeListChatModel(
            responses=["Use the Atlas Secure client. [1]"]
        ),
    )
    history = [
        ConversationTurn(role="user", content="Which VPN tool do we use?"),
        ConversationTurn(
            role="assistant",
            content="The available guidance mentions Atlas Secure.",
        ),
    ]

    prepared = await service.prepare_stream(
        question="How do I connect to it?",
        records=records,
        history=history,
    )
    streamed = [token async for token in service.stream_answer(prepared)]

    assert len(prepared["citations"]) > 0
    assert "".join(streamed) == "Use the Atlas Secure client. [1]"
