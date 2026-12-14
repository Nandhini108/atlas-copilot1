import random
import time

import httpx

from atlas.models.errors import AtlasIngestionError


def create_http_client(
    base_url: str,
    token: str | None = None,
) -> httpx.Client:
    headers = {
        "Accept": "application/json",
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    return httpx.Client(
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
