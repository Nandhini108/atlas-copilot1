import pytest
from pydantic import ValidationError

from atlas.ingest.schema import (
    CorpusRecord,
    api_ticket_to_corpus_record,
    markdown_to_corpus_record,
    ticket_to_corpus_record,
)


def test_corpus_record_valid_document() -> None:
    record = CorpusRecord(
        id="kb:vpn-setup#1",
        source="markdown",
        kind="document",
        title="VPN Troubleshooting",
        text="Check your VPN credentials.",
        metadata={"heading": "Connection Problems"},
    )

    assert record.id == "kb:vpn-setup#1"
    assert record.source == "markdown"
    assert record.kind == "document"
    assert record.metadata["heading"] == "Connection Problems"


def test_corpus_record_valid_ticket() -> None:
    record = CorpusRecord(
        id="ticket:1001",
        source="csv",
        kind="ticket",
        title="VPN issue",
        text="User cannot connect to VPN.",
        metadata={"priority": "high"},
    )

    assert record.source == "csv"
    assert record.kind == "ticket"


def test_corpus_record_rejects_invalid_source() -> None:
    with pytest.raises(ValidationError):
        CorpusRecord(
            id="ticket:1001",
            source="database",
            kind="ticket",
            title="VPN issue",
            text="VPN connection failure.",
        )


def test_corpus_record_rejects_empty_title() -> None:
    with pytest.raises(ValidationError):
        CorpusRecord(
            id="ticket:1001",
            source="csv",
            kind="ticket",
            title="",
            text="VPN connection failure.",
        )


def test_markdown_to_corpus_record():
    raw = {
        "doc": "vpn-guide",
        "heading": "Connection Problems",
        "body": "Check your internet connection.",
        "owner": "IT Support",
        "tags": ["network", "vpn"],
    }

    record = markdown_to_corpus_record(raw, section_number=1)

    assert record.id == "kb:vpn-guide#1"
    assert record.source == "markdown"
    assert record.kind == "document"
    assert record.title == "Connection Problems"
    assert record.text == "Check your internet connection."
    assert record.metadata["owner"] == "IT Support"
    assert record.metadata["tags"] == "network, vpn"


def test_ticket_to_corpus_record():
    raw = {
        "id": "1001",
        "title": "VPN issue",
        "priority": "HIGH",
        "category": "software",
        "created_at": "2026-01-27",
        "closed_at": "2026-01-27 18:58:23",
        "customer_id": "C-057",
        "tags": "outlook",
    }

    record = ticket_to_corpus_record(raw)

    assert "Category: software" in record.text
    assert "Priority: high" in record.text
    assert "Tags: outlook" in record.text

    assert record.created_at is not None
    assert record.metadata["category"] == "software"
    assert record.metadata["customer_id"] == "C-057"
    assert record.metadata["tags"] == "outlook"
    assert record.metadata["closed_at"] == "2026-01-27T18:58:23"


def test_api_ticket_to_corpus_record():
    raw = {
        "id": "1042",
        "title": "VPN connection failure",
        "priority": "HIGH",
        "category": "software",
        "created_at": "2026-01-27",
        "closed_at": "",
        "customer_id": "C-058",
        "tags": "vpn",
    }

    record = api_ticket_to_corpus_record(raw)

    assert record.metadata["category"] == "software"
    assert record.metadata["customer_id"] == "C-058"
    assert record.metadata["tags"] == "vpn"
    assert record.metadata["closed_at"] == ""
    assert record.created_at is not None


def test_api_ticket_to_corpus_record_rejects_invalid_id():
    raw = {
        "id": "not-a-number",
        "title": "VPN connection failure",
        "priority": "HIGH",
    }

    with pytest.raises(ValidationError):
        api_ticket_to_corpus_record(raw)
