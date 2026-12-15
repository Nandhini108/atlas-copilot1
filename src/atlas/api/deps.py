from functools import lru_cache
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import Depends, Request
from pydantic_settings import BaseSettings, SettingsConfigDict

from atlas.ingest.schema import (
    CorpusRecord,
    markdown_to_corpus_record,
    ticket_to_corpus_record,
)
from atlas.ingest.schemas import validate_ticket_rows
from atlas.ingest.sources import load_config, read_csv, read_markdown


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ATLAS_",
        extra="ignore",
    )

    version: str = "0.4.0"
    raw_data_dir: Path = Path("data/raw")
    api_base_url: str = "https://example.com"
    sources_config: Path = Path("sources.yaml")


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


SourcesConfigDep = Annotated[dict, Depends(get_sources_config)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
StoreDep = Annotated[DocumentStore, Depends(get_store)]
HttpDep = Annotated[httpx.AsyncClient, Depends(get_http)]
