import asyncio
from collections.abc import Awaitable, Iterable


async def gather_limited[T](
    coros: Iterable[Awaitable[T]],
    limit: int,
) -> list[T]:
    """Run awaitables concurrently with a maximum concurrency limit."""

    if limit <= 0:
        raise ValueError("Concurrency limit must be greater than zero")

    semaphore = asyncio.Semaphore(limit)

    async def run_limited(
        coro: Awaitable[T],
    ) -> T:
        async with semaphore:
            return await coro

    return await asyncio.gather(*(run_limited(coro) for coro in coros))
