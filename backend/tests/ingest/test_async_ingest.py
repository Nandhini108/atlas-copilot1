import asyncio

import httpx
import pytest

from atlas.ingest.http import aingest


@pytest.mark.asyncio
async def test_aingest_preserves_order_and_limits_concurrency():
    active = 0
    peak = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal active, peak

        active += 1
        peak = max(peak, active)

        item_id = int(request.url.path.split("/")[-1])

        await asyncio.sleep(0.02)

        active -= 1

        return httpx.Response(
            200,
            json={"id": item_id},
        )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://test.local",
    ) as client:
        result = await aingest(client, [1, 2, 3, 4, 5, 6], limit=2)

    assert [record["id"] for record in result.records] == [1, 2, 3, 4, 5, 6]
    assert result.failed == []
    assert peak <= 2


@pytest.mark.asyncio
async def test_aingest_records_failed_ids():
    async def handler(request: httpx.Request) -> httpx.Response:
        item_id = int(request.url.path.split("/")[-1])

        if item_id == 2:
            return httpx.Response(404)

        return httpx.Response(200, json={"id": item_id})

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://test.local",
    ) as client:
        result = await aingest(client, [1, 2, 3], limit=2)

    assert [record["id"] for record in result.records] == [1, 3]
    assert result.failed == [2]


@pytest.mark.asyncio
async def test_aingest_rejects_invalid_limit():
    async with httpx.AsyncClient(
        base_url="https://test.local",
    ) as client:
        with pytest.raises(ValueError, match="limit"):
            await aingest(client, [1, 2], limit=0)
