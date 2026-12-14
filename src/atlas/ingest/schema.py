from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .schemas import TicketInput


class CorpusRecord(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    id: str = Field(min_length=1)
    source: Literal["markdown", "csv", "api"]
    kind: Literal["document", "ticket"]
    title: str = Field(min_length=1)
    text: str = Field(min_length=1)
    created_at: datetime | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


def markdown_to_corpus_record(
    raw: dict,
    section_number: int,
) -> CorpusRecord:
    return CorpusRecord(
        id=f"kb:{raw['doc']}#{section_number}",
        source="markdown",
        kind="document",
        title=raw["heading"],
        text=raw["body"],
        metadata={
            "owner": str(raw.get("owner", "")),
            "tags": ", ".join(raw.get("tags", [])),
        },
    )


def ticket_to_corpus_record(raw: dict) -> CorpusRecord:
    ticket = TicketInput.model_validate(raw)

    return CorpusRecord(
        id=f"ticket:{ticket.id}",
        source="csv",
        kind="ticket",
        title=ticket.title,
        text=(
            f"Title: {ticket.title}\n"
            f"Category: {ticket.category}\n"
            f"Priority: {ticket.priority}\n"
            f"Tags: {ticket.tags}"
        ),
        created_at=ticket.created_at,
        metadata={
            "priority": ticket.priority,
            "category": ticket.category,
            "closed_at": (ticket.closed_at.isoformat() if ticket.closed_at else ""),
            "customer_id": ticket.customer_id,
            "tags": ticket.tags,
        },
    )


def api_ticket_to_corpus_record(raw: dict) -> CorpusRecord:
    ticket = TicketInput.model_validate(raw)

    return CorpusRecord(
        id=f"ticket:{ticket.id}",
        source="api",
        kind="ticket",
        title=ticket.title,
        text=(
            f"Title: {ticket.title}\n"
            f"Category: {ticket.category}\n"
            f"Priority: {ticket.priority}\n"
            f"Tags: {ticket.tags}"
        ),
        created_at=ticket.created_at,
        metadata={
            "priority": ticket.priority,
            "category": ticket.category,
            "closed_at": (ticket.closed_at.isoformat() if ticket.closed_at else ""),
            "customer_id": ticket.customer_id,
            "tags": ticket.tags,
        },
    )
