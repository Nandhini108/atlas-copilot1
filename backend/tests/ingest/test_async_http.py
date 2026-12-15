import asyncio

import httpx
import pytest

from atlas.ingest.http import (
    afetch_pages,
    aget_with_retry,
)


@pytest.mark.asyncio
async def test_aget_with_retry_retries_429() -> None:
    attempts = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})

        return httpx.Response(200, json={"items": []})

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://test.atlas",
    ) as client:
        response = await aget_with_retry(
            client,
            "/tickets",
            tries=3,
        )

    assert response.status_code == 200
    assert attempts == 2


@pytest.mark.asyncio
async def test_afetch_pages_preserves_page_order() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])

        await asyncio.sleep(0.01)

        next_page = page + 1 if page < 3 else None

        return httpx.Response(
            200,
            json={
                "items": [{"id": page}],
                "next_page": next_page,
            },
        )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://test.atlas",
    ) as client:
        pages, failed_page = await afetch_pages(
            client,
            "/tickets",
        )

    assert list(pages.keys()) == [1, 2, 3]
    assert failed_page is None


@pytest.mark.asyncio
async def test_afetch_pages_returns_partial_results_on_failure() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])

        if page == 2:
            return httpx.Response(500)

        return httpx.Response(
            200,
            json={
                "items": [{"id": page}],
                "next_page": page + 1,
            },
        )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://test.atlas",
    ) as client:
        pages, failed_page = await afetch_pages(
            client,
            "/tickets",
            start=1,
        )

    assert pages == {1: [{"id": 1}]}
    assert failed_page == 2
