import asyncio
import random
import time

import httpx

from atlas.ingest.results import IngestResult
from atlas.models.errors import AtlasIngestionError


def create_http_client(
    base_url: str,
    token: str | None = None,
) -> httpx.Client:
    headers = {"Accept": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    return httpx.Client(
        base_url=base_url,
        headers=headers,
        timeout=10.0,
    )


def create_async_http_client(
    base_url: str,
    token: str | None = None,
) -> httpx.AsyncClient:
    headers = {"Accept": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    return httpx.AsyncClient(
        base_url=base_url,
        headers=headers,
        timeout=10.0,
    )


def backoff(
    attempt: int,
    response: httpx.Response | None,
    base: float = 1.0,
    cap: float = 30.0,
) -> float:
    if response is not None:
        retry_after = response.headers.get("Retry-After")

        if retry_after and retry_after.isdigit():
            return min(float(retry_after), cap)

    return random.uniform(
        0,
        min(cap, base * 2**attempt),
    )


RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def get_with_retry(
    client: httpx.Client,
    path: str,
    *,
    tries: int = 5,
    **kwargs,
) -> httpx.Response:
    if tries < 1:
        raise ValueError("tries must be at least 1")

    for attempt in range(tries):
        try:
            response = client.get(path, **kwargs)

            if response.status_code not in RETRYABLE_STATUS_CODES:
                response.raise_for_status()
                return response

        except httpx.TransportError:
            response = None

        if attempt < tries - 1:
            delay = backoff(attempt, response)
            time.sleep(delay)

    raise AtlasIngestionError(f"{path}: failed after {tries} attempts")


async def aget_with_retry(
    client: httpx.AsyncClient,
    path: str,
    *,
    tries: int = 5,
    **kwargs,
) -> httpx.Response:
    """Send an asynchronous GET request with retry and backoff."""

    if tries < 1:
        raise ValueError("tries must be at least 1")

    for attempt in range(tries):
        try:
            response = await client.get(path, **kwargs)

            if response.status_code not in RETRYABLE_STATUS_CODES:
                response.raise_for_status()
                return response

        except httpx.TransportError:
            response = None

        if attempt < tries - 1:
            delay = backoff(attempt, response)
            await asyncio.sleep(delay)

    raise AtlasIngestionError(f"{path}: failed after {tries} attempts")


def fetch_all(
    client: httpx.Client,
    path: str,
) -> list[dict]:
    rows = []
    page = 1

    while page is not None:
        response = get_with_retry(
            client,
            path,
            params={"page": page, "size": 20},
        )

        body = response.json()
        rows.extend(body["items"])
        page = body["next_page"]

    return rows


def fetch_pages(
    client: httpx.Client,
    path: str,
    start: int = 1,
) -> tuple[dict[int, list[dict]], int | None]:
    pages: dict[int, list[dict]] = {}
    page = start

    while page is not None:
        try:
            response = get_with_retry(
                client,
                path,
                params={"page": page, "size": 20},
            )

        except (AtlasIngestionError, httpx.HTTPStatusError):
            return pages, page

        body = response.json()
        pages[page] = body["items"]
        page = body["next_page"]

    return pages, None


async def afetch_pages(
    client: httpx.AsyncClient,
    path: str,
    start: int = 1,
    page_size: int = 20,
) -> tuple[dict[int, list[dict]], int | None]:
    """Fetch pages asynchronously and preserve partial results on failure."""
    if start < 1:
        raise ValueError("start must be at least 1")

    if page_size < 1:
        raise ValueError("page_size must be at least 1")
    pages: dict[int, list[dict]] = {}
    page: int | None = start

    while page is not None:
        try:
            response = await aget_with_retry(
                client,
                path,
                params={"page": page, "size": page_size},
            )

        except (AtlasIngestionError, httpx.HTTPStatusError):
            return pages, page

        body = response.json()

        pages[page] = body["items"]
        page = body["next_page"]

    return pages, None


async def aingest(
    client: httpx.AsyncClient,
    ids: list[int],
    limit: int = 10,
) -> IngestResult:
    """Fetch multiple items concurrently with a bounded request limit."""

    if limit < 1:
        raise ValueError("limit must be at least 1")

    result = IngestResult()
    semaphore = asyncio.Semaphore(limit)

    async def fetch_one(item_id: int) -> tuple[int, dict | None]:
        async with semaphore:
            try:
                response = await aget_with_retry(
                    client,
                    f"/items/{item_id}",
                )
                return item_id, response.json()

            except (AtlasIngestionError, httpx.HTTPStatusError):
                return item_id, None

    fetched = await asyncio.gather(*(fetch_one(item_id) for item_id in ids))

    # Process in input order, not request-completion order.
    for item_id, record in fetched:
        if record is None:
            result.failed.append(item_id)
        else:
            result.add(record)

    return result
