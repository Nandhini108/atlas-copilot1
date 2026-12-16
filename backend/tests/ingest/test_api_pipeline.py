import httpx

from atlas.ingest.http import fetch_all
from atlas.ingest.schema import api_ticket_to_corpus_record
from atlas.ingest.schemas import validate_ticket_rows


def test_api_ingestion_end_to_end():
    records = [
        {
            "id": i,
            "title": f"Ticket {i}",
            "priority": "HIGH",
            "category": "software",
            "created_at": "2026-01-27",
            "closed_at": "",
            "customer_id": f"C-{i:03d}",
            "tags": "support",
        }
        for i in range(1, 96)
    ]

    # Introduce one invalid record.
    records[17]["id"] = "not-a-number"

    def handler(request: httpx.Request):
        page = int(request.url.params["page"])
        size = int(request.url.params["size"])

        start = (page - 1) * size
        end = start + size

        items = records[start:end]
        next_page = page + 1 if end < len(records) else None

        return httpx.Response(
            200,
            json={
                "items": items,
                "next_page": next_page,
            },
        )

    transport = httpx.MockTransport(handler)

    with httpx.Client(
        base_url="https://mock-api.example.com",
        transport=transport,
    ) as client:
        fetched_records = fetch_all(client, "/tickets")

    valid_tickets, rejected = validate_ticket_rows(
        fetched_records,
        source="api",
    )

    corpus_records = [
        api_ticket_to_corpus_record(ticket.model_dump()) for ticket in valid_tickets
    ]

    assert len(fetched_records) == 95
    assert len(valid_tickets) == 94
    assert len(rejected) == 1
    assert len(corpus_records) == 94
    assert corpus_records[0].source == "api"
