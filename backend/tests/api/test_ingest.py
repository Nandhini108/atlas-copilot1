import httpx
import pytest
from fastapi.testclient import TestClient

from atlas.api.deps import DocumentStore, get_http, get_store
from atlas.api.main import app


@pytest.fixture
def store():
    return DocumentStore()


@pytest.fixture
def client(store):
    app.dependency_overrides[get_store] = lambda: store

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_ingest_markdown(client, store):
    response = client.post(
        "/ingest",
        json={"sources": ["markdown"]},
    )

    assert response.status_code == 200
    assert response.json()["rows"] > 0
    assert response.json()["rejects"] == 0

    items, total = store.list(source="markdown")
    assert total > 0


def test_ingest_csv(client, store):
    response = client.post(
        "/ingest",
        json={"sources": ["csv"]},
    )

    assert response.status_code == 200
    assert response.json()["rows"] > 0
    assert response.json()["rejects"] >= 0

    items, total = store.list(source="csv")
    assert total > 0


def test_ingest_invalid_source(client):
    response = client.post(
        "/ingest",
        json={"sources": ["invalid"]},
    )

    assert response.status_code == 422


def test_ingest_empty_sources(client):
    response = client.post(
        "/ingest",
        json={"sources": []},
    )

    assert response.status_code == 422


def test_ingest_api_partial_failure(client):
    import asyncio

    def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])

        if page == 2:
            return httpx.Response(500)

        return httpx.Response(
            200,
            json={
                "items": [],
                "next_page": 2,
            },
        )

    transport = httpx.MockTransport(handler)

    async_client = httpx.AsyncClient(
        transport=transport,
        base_url="https://test.atlas",
    )

    app.dependency_overrides[get_http] = lambda: async_client

    try:
        response = client.post(
            "/ingest",
            json={"sources": ["api"]},
        )
    finally:
        app.dependency_overrides.pop(get_http, None)
        asyncio.run(async_client.aclose())

    assert response.status_code == 502

    detail = response.json()["detail"]

    assert any("page 2" in failure for failure in detail)


def test_ingest_api_success(client, store):
    import asyncio

    def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])

        if page == 1:
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "id": 101,
                            "title": "VPN connection issue",
                            "priority": "high",
                            "category": "Network",
                            "customer_id": "C101",
                            "tags": "vpn,network",
                            "created_at": "2026-12-01T10:30:00Z",
                        }
                    ],
                    "next_page": None,
                },
            )

        return httpx.Response(404)

    async_client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://test.atlas",
    )

    app.dependency_overrides[get_http] = lambda: async_client

    try:
        response = client.post(
            "/ingest",
            json={"sources": ["api"]},
        )
    finally:
        app.dependency_overrides.pop(get_http, None)
        asyncio.run(async_client.aclose())

    assert response.status_code == 200

    result = response.json()
    assert result["rows"] == 1
    assert result["rejects"] == 0
    assert result["failures"] == []

    record = store.get("ticket:101")

    assert record is not None
    assert record.source == "api"
    assert record.title == "VPN connection issue"
    assert record.metadata["priority"] == "high"
    assert record.metadata["customer_id"] == "C101"


def test_ingest_api_preserves_records_when_later_page_fails(client, store):
    import asyncio

    def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])

        if page == 2:
            return httpx.Response(500)

        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": 102,
                        "title": "Email synchronization issue",
                        "priority": "medium",
                        "category": "Email",
                        "customer_id": "C102",
                        "tags": "email,sync",
                    }
                ],
                "next_page": 2,
            },
        )

    async_client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://test.atlas",
    )

    app.dependency_overrides[get_http] = lambda: async_client

    try:
        response = client.post(
            "/ingest",
            json={"sources": ["api"]},
        )
    finally:
        app.dependency_overrides.pop(get_http, None)
        asyncio.run(async_client.aclose())

    assert response.status_code == 200

    result = response.json()
    assert result["rows"] == 1
    assert result["rejects"] == 0
    assert any("page 2" in failure for failure in result["failures"])

    record = store.get("ticket:102")
    assert record is not None
    assert record.source == "api"
