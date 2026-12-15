from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from atlas.api.deps import StoreDep
from atlas.api.schemas import DocumentOut, Page, SourceType

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=Page[DocumentOut])
def list_documents(
    store: StoreDep,
    source: SourceType | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[DocumentOut]:
    records, total = store.list(
        source=source,
        limit=limit,
        offset=offset,
    )

    return Page[DocumentOut](
        items=[DocumentOut.model_validate(record) for record in records],
        total=total,
    )


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(
    doc_id: str,
    store: StoreDep,
) -> DocumentOut:
    record = store.get(doc_id)

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document {doc_id!r} not found",
        )

    return DocumentOut.model_validate(record)
