from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import Depends, HTTPException, Request, status
from langchain_openai import ChatOpenAI
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from atlas.agents.graph import LangGraphAgentService
from atlas.ingest.schema import (
    CorpusRecord,
    markdown_to_corpus_record,
    ticket_to_corpus_record,
)
from atlas.ingest.schemas import validate_ticket_rows
from atlas.ingest.sources import load_config, read_csv, read_markdown
from atlas.llm.openai_provider import OpenAIProvider
from atlas.llm.service import LLMService
from atlas.rag.embeddings import OpenAIEmbedder
from atlas.rag.memory import ConversationMemory
from atlas.rag.service import RagService
from atlas.rag.store import ChromaVectorStore


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ATLAS_",
        env_file=".env",
        extra="ignore",
    )

    version: str = "0.4.0"
    raw_data_dir: Path = Path("data/raw")
    api_base_url: str = "https://example.com"
    sources_config: Path = Path("backend/sources.yaml")
    openai_api_key: str = Field(
        default="",
        repr=False,
        validation_alias="OPENAI_API_KEY",
    )
    openai_model: str = Field(
        default="gpt-4.1-mini",
        validation_alias="OPENAI_MODEL",
    )
    openai_timeout: float = 30.0
    chroma_persist_dir: Path = Path("data/chroma")
    agent_checkpoint_path: Path = Path("data/agent-checkpoints.sqlite")
    embedding_model: str = Field(
        default="text-embedding-3-small",
        validation_alias="OPENAI_EMBEDDING_MODEL",
    )
    llm_max_retries: int = Field(default=2, ge=0, le=5)
    llm_max_request_cost_usd: float = Field(default=0.02, gt=0)
    agent_max_steps: int = Field(default=5, ge=1, le=8)
    llm_input_cost_per_1m_usd: float = Field(default=0.40, ge=0)
    llm_output_cost_per_1m_usd: float = Field(default=1.60, ge=0)
    langsmith_tracing: bool = Field(
        default=False,
        validation_alias="LANGSMITH_TRACING",
    )
    langsmith_api_key: str = Field(
        default="",
        repr=False,
        validation_alias="LANGSMITH_API_KEY",
    )
    langsmith_project: str = Field(
        default="atlas-copilot-day13",
        validation_alias="LANGSMITH_PROJECT",
    )


class DocumentStore:
    def __init__(self) -> None:
        self._records: dict[str, CorpusRecord] = {}

    def add(self, record: CorpusRecord) -> None:
        self._records[record.id] = record

    def list(
        self,
        source: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[CorpusRecord], int]:
        records = list(self._records.values())

        if source is not None:
            records = [record for record in records if record.source == source]

        total = len(records)
        return records[offset : offset + limit], total

    def get(self, doc_id: str) -> CorpusRecord | None:
        return self._records.get(doc_id)

    def all_records(self) -> Sequence[CorpusRecord]:
        return list(self._records.values())


def load_initial_documents(settings: Settings) -> DocumentStore:
    store = DocumentStore()

    kb_dir = settings.raw_data_dir / "kb"

    if kb_dir.exists():
        for path in sorted(kb_dir.glob("*.md")):
            rows = read_markdown(path)

            for index, row in enumerate(rows, start=1):
                store.add(markdown_to_corpus_record(row, index))

    tickets_path = settings.raw_data_dir / "tickets.csv"

    if tickets_path.exists():
        rows = read_csv(tickets_path)
        valid, _ = validate_ticket_rows(rows, source="csv")

        for ticket in valid:
            store.add(ticket_to_corpus_record(ticket.model_dump()))

    return store


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_sources_config() -> dict:
    return load_config(get_settings().sources_config)


@lru_cache
def get_store() -> DocumentStore:
    return load_initial_documents(get_settings())


def get_http(request: Request) -> httpx.AsyncClient:
    return request.app.state.http


@lru_cache
def get_llm_service() -> LLMService:
    settings = get_settings()

    provider = OpenAIProvider(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        timeout=settings.openai_timeout,
    )

    return LLMService(
        provider=provider,
        max_request_cost_usd=settings.llm_max_request_cost_usd,
        input_cost_per_1m_usd=settings.llm_input_cost_per_1m_usd,
        output_cost_per_1m_usd=settings.llm_output_cost_per_1m_usd,
    )


@lru_cache
def get_conversation_memory() -> ConversationMemory:
    return ConversationMemory()


def get_agent_service(request: Request) -> LangGraphAgentService:
    agent_service = getattr(request.app.state, "agent_service", None)
    if agent_service is not None:
        return agent_service

    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OPENAI_API_KEY is required to run the agent.",
        )

    agent_service = LangGraphAgentService(
        llm_service=get_llm_service(),
        rag_service=get_rag_service(),
        checkpointer=request.app.state.agent_checkpointer,
        max_steps=settings.agent_max_steps,
        cost_budget_usd=settings.llm_max_request_cost_usd,
    )
    request.app.state.agent_service = agent_service
    return agent_service


@lru_cache
def get_rag_service() -> RagService:
    settings = get_settings()

    return RagService(
        vector_store=ChromaVectorStore(settings.chroma_persist_dir),
        embedder=OpenAIEmbedder(
            api_key=settings.openai_api_key,
            model=settings.embedding_model,
            timeout=settings.openai_timeout,
        ),
        llm_service=(get_llm_service() if settings.openai_api_key else None),
        embedding_model=settings.embedding_model,
        streaming_model=(
            ChatOpenAI(
                model=settings.openai_model,
                api_key=SecretStr(settings.openai_api_key),
                timeout=settings.openai_timeout,
                max_retries=0,
                temperature=0,
                streaming=True,
                max_completion_tokens=700,
            )
            if settings.openai_api_key
            else None
        ),
        langsmith_tracing=settings.langsmith_tracing,
        langsmith_api_key=settings.langsmith_api_key,
        langsmith_project=settings.langsmith_project,
    )


SourcesConfigDep = Annotated[dict, Depends(get_sources_config)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
StoreDep = Annotated[DocumentStore, Depends(get_store)]
HttpDep = Annotated[httpx.AsyncClient, Depends(get_http)]
LLMServiceDep = Annotated[LLMService, Depends(get_llm_service)]
RagServiceDep = Annotated[RagService, Depends(get_rag_service)]
ConversationMemoryDep = Annotated[
    ConversationMemory,
    Depends(get_conversation_memory),
]
AgentServiceDep = Annotated[
    LangGraphAgentService,
    Depends(get_agent_service),
]
