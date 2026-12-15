from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from atlas.api.schemas import (
    DocumentOut,
    HealthResponse,
    IngestReport,
    IngestRequest,
    Page,
)


def test_health_response():
    response = HealthResponse(version="0.4.0")

    assert response.status == "ok"
    assert response.version == "0.4.0"


def test_ingest_request_accepts_valid_sources():
    request = IngestRequest(sources=["markdown", "csv"])

    assert request.sources == ["markdown", "csv"]


def test_ingest_request_rejects_empty_sources():
    with pytest.raises(ValidationError):
        IngestRequest(sources=[])


def test_ingest_request_rejects_unknown_source():
    with pytest.raises(ValidationError):
        IngestRequest(sources=["pdf"])


def test_ingest_report():
    report = IngestReport(
        rows=100,
        rejects=5,
        failures=["tickets.csv"],
    )

    assert report.rows == 100
    assert report.rejects == 5
    assert report.failures == ["tickets.csv"]


def test_document_out():
    document = DocumentOut(
        id="kb:vpn-guide#1",
        title="VPN setup",
        text="Steps to configure VPN.",
        source="markdown",
        created_at=datetime.now(UTC),
    )

    assert document.id == "kb:vpn-guide#1"
    assert document.source == "markdown"


def test_page_of_documents():
    document = DocumentOut(
        id="kb:vpn-guide#1",
        title="VPN setup",
        text="Steps to configure VPN.",
        source="markdown",
    )

    page = Page[DocumentOut](
        items=[document],
        total=1,
    )

    assert len(page.items) == 1
    assert page.total == 1
