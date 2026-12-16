import asyncio

import pytest

from atlas.aio import gather_limited


@pytest.mark.asyncio
async def test_gather_limited_respects_concurrency_limit():
    state = {"current": 0, "peak": 0}

    async def operation(value: int) -> int:
        state["current"] += 1
        state["peak"] = max(
            state["peak"],
            state["current"],
        )

        try:
            await asyncio.sleep(0.05)
            return value
        finally:
            state["current"] -= 1

    results = await gather_limited(
        [operation(i) for i in range(10)],
        limit=3,
    )

    assert len(results) == 10
    assert state["peak"] <= 3
    assert state["peak"] == 3


@pytest.mark.asyncio
async def test_gather_limited_preserves_result_order():
    async def operation(value: int) -> int:
        await asyncio.sleep((5 - value) * 0.02)
        return value

    results = await gather_limited(
        [operation(i) for i in range(5)],
        limit=5,
    )

    assert results == [0, 1, 2, 3, 4]


@pytest.mark.asyncio
async def test_gather_limited_rejects_zero_limit():
    with pytest.raises(ValueError):
        await gather_limited([], limit=0)
