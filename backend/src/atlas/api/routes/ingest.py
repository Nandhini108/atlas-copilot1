import asyncio
from pathlib import Path

from fastapi import APIRouter, HTTPException, status

from atlas.api.deps import (
    DocumentStore,
    HttpDep,
    SettingsDep,
    SourcesConfigDep,
    StoreDep,
)
from atlas.api.schemas import IngestReport, IngestRequest
from atlas.ingest.http import afetch_pages
from atlas.ingest.schema import (
    api_ticket_to_corpus_record,
    markdown_to_corpus_record,
    ticket_to_corpus_record,
)
from atlas.ingest.schemas import validate_ticket_rows
from atlas.ingest.sources import read_csv, read_markdown

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("", response_model=IngestReport)
async def ingest(
    body: IngestRequest,
    settings: SettingsDep,
    store: StoreDep,
    client: HttpDep,
    sources_config: SourcesConfigDep,
) -> IngestReport:
    rows = 0
    rejects = 0
    failures: list[str] = []

    for source in body.sources:
        try:
            if source == "markdown":
                directory = Path(sources_config["markdown"]["path"])
                rows, rejects = await ingest_markdown(
                    directory,
                    store,
                    rows,
                    rejects,
                )

            elif source == "csv":
                csv_config = sources_config["csv"]
                csv_path = Path(csv_config["path"])

                rows, rejects = await ingest_csv(
                    csv_path,
                    store,
                    rows,
                    rejects,
                )
            elif source == "api":
                api_config = sources_config["api"]

                api_rows, failed_page = await afetch_pages(
                    client,
                    "/tickets",
                    page_size=int(api_config["page_size"]),
                )

                if failed_page is not None:
                    failures.append(f"API ingestion stopped at page {failed_page}")

                for page_rows in api_rows.values():
                    valid, bad = validate_ticket_rows(
                        page_rows,
                        source="api",
                    )

                    rejects += len(bad)

                    for ticket in valid:
                        record = api_ticket_to_corpus_record(ticket.model_dump())
                        store.add(record)
                        rows += 1

        except Exception as exc:
            failures.append(f"{source}: {exc}")

    if failures and rows == 0 and rejects == 0:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=failures,
        )

    return IngestReport(
        rows=rows,
        rejects=rejects,
        failures=failures,
    )


async def ingest_markdown(
    directory: Path,
    store: DocumentStore,
    rows: int,
    rejects: int,
) -> tuple[int, int]:
    if not directory.exists():
        return rows, rejects

    files = sorted(directory.glob("*.md"))

    for path in files:
        raw_rows = await asyncio.to_thread(read_markdown, path)

        for index, raw in enumerate(raw_rows, start=1):
            try:
                store.add(markdown_to_corpus_record(raw, index))
                rows += 1
            except Exception:
                rejects += 1

    return rows, rejects


async def ingest_csv(
    path: Path,
    store: DocumentStore,
    rows: int,
    rejects: int,
) -> tuple[int, int]:
    if not path.exists():
        return rows, rejects

    raw_rows = await asyncio.to_thread(read_csv, path)

    valid, bad = validate_ticket_rows(raw_rows, source="csv")
    rejects += len(bad)

    for ticket in valid:
        try:
            store.add(ticket_to_corpus_record(ticket.model_dump()))
            rows += 1
        except Exception:
            rejects += 1

    return rows, rejects
