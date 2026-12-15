import httpx
import pytest

from atlas.ingest.http import (
    backoff,
    create_http_client,
    fetch_all,
    fetch_pages,
    get_with_retry,
)
from atlas.models.errors import AtlasIngestionError


def test_create_http_client():
    client = create_http_client(
        base_url="https://api.example.com",
    )

    assert str(client.base_url) == "https://api.example.com"
    assert client.timeout.read == 10.0
    assert client.headers["Accept"] == "application/json"

    client.close()


def test_create_http_client_with_token():
    client = create_http_client(
        base_url="https://api.example.com",
        token="test-token",
    )

    assert client.headers["Authorization"] == "Bearer test-token"

    client.close()


def test_backoff_uses_retry_after():
    response = httpx.Response(
        429,
        headers={"Retry-After": "5"},
    )

    assert backoff(0, response) == 5.0


def test_backoff_caps_retry_after():
    response = httpx.Response(
        429,
        headers={"Retry-After": "60"},
    )

    assert backoff(0, response) == 30.0


def test_backoff_uses_exponential_jitter():
    delay = backoff(2, None)

    assert 0 <= delay <= 4


def test_get_with_retry_success():
    def handler(request):
        return httpx.Response(200, json={"message": "success"})

    transport = httpx.MockTransport(handler)

    with httpx.Client(
        transport=transport,
        base_url="https://mock.atlas",
    ) as client:
        response = get_with_retry(client, "/tickets")

    assert response.status_code == 200
    assert response.json()["message"] == "success"


def test_get_with_retry_after_429(monkeypatch):
    attempts = 0
    waits = []

    def handler(request):
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "1"})

        return httpx.Response(200, json={"message": "success"})

    monkeypatch.setattr("atlas.ingest.http.time.sleep", waits.append)

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://mock.atlas",
    ) as client:
        response = get_with_retry(client, "/tickets")

    assert response.status_code == 200
    assert attempts == 2
    assert waits == [1.0]


def test_get_with_retry_does_not_retry_404():
    attempts = 0

    def handler(request):
        nonlocal attempts
        attempts += 1
        return httpx.Response(404)

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://mock.atlas",
    ) as client:
        with pytest.raises(httpx.HTTPStatusError):
            get_with_retry(client, "/missing")

    assert attempts == 1


def test_get_with_retry_exhausted(monkeypatch):
    attempts = 0

    def handler(request):
        nonlocal attempts
        attempts += 1
        return httpx.Response(503)

    monkeypatch.setattr("atlas.ingest.http.time.sleep", lambda delay: None)

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://mock.atlas",
    ) as client:
        with pytest.raises(AtlasIngestionError):
            get_with_retry(client, "/tickets", tries=3)

    assert attempts == 3


def test_fetch_all_retrieves_all_pages():
    records = [
        {"id": i, "title": f"Ticket {i}", "priority": "high"} for i in range(1, 96)
    ]

    requested_pages = []

    def handler(request):
        page = int(request.url.params["page"])
        size = int(request.url.params["size"])

        requested_pages.append(page)

        start = (page - 1) * size
        items = records[start : start + size]

        next_page = page + 1 if start + size < len(records) else None

        return httpx.Response(
            200,
            json={
                "items": items,
                "next_page": next_page,
            },
        )

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://mock.atlas",
    ) as client:
        result = fetch_all(client, "/tickets")

    assert len(result) == 95
    assert requested_pages == [1, 2, 3, 4, 5]
    assert result[0]["id"] == 1
    assert result[-1]["id"] == 95


def test_fetch_pages_preserves_successful_pages(monkeypatch):
    requested_pages = []

    def handler(request):
        page = int(request.url.params["page"])
        requested_pages.append(page)

        if page == 3:
            return httpx.Response(404)

        return httpx.Response(
            200,
            json={
                "items": [{"id": page}],
                "next_page": page + 1,
            },
        )

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://mock.atlas",
    ) as client:
        pages, failed_page = fetch_pages(client, "/tickets")

    assert requested_pages == [1, 2, 3]
    assert list(pages.keys()) == [1, 2]
    assert pages[1] == [{"id": 1}]
    assert pages[2] == [{"id": 2}]
    assert failed_page == 3


def test_fetch_pages_can_resume_from_failed_page():
    requested_pages = []

    def handler(request):
        page = int(request.url.params["page"])
        requested_pages.append(page)

        next_page = page + 1 if page < 5 else None

        return httpx.Response(
            200,
            json={
                "items": [{"id": page}],
                "next_page": next_page,
            },
        )

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://mock.atlas",
    ) as client:
        pages, failed_page = fetch_pages(
            client,
            "/tickets",
            start=3,
        )

    assert requested_pages == [3, 4, 5]
    assert list(pages.keys()) == [3, 4, 5]
    assert failed_page is None
