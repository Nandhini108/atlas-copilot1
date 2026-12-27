from dataclasses import dataclass
from hashlib import sha256

from atlas.ingest.schema import CorpusRecord


@dataclass(frozen=True)
class TextChunk:
    id: str
    document_id: str
    text: str
    metadata: dict[str, str | int]


def record_fingerprint(record: CorpusRecord) -> str:
    content = record.model_dump_json(exclude_none=True)
    return sha256(content.encode("utf-8")).hexdigest()


def chunk_record(
    record: CorpusRecord,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[TextChunk]:
    if chunk_size < 1:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be between zero and chunk_size - 1.")

    text = record.text.strip()
    chunks: list[TextChunk] = []
    start = 0
    index = 0
    document_key = sha256(record.id.encode("utf-8")).hexdigest()

    while start < len(text):
        end = min(start + chunk_size, len(text))

        if end < len(text):
            boundary = max(
                text.rfind("\n", start + chunk_size // 2, end),
                text.rfind(" ", start + chunk_size // 2, end),
            )

            if boundary > start:
                end = boundary

        body = text[start:end].strip()

        if body:
            metadata: dict[str, str | int] = {
                "document_id": record.id,
                "title": record.title,
                "source": record.source,
                "kind": record.kind,
                "chunk_index": index,
            }

            metadata.update(
                {
                    f"meta_{key}": value
                    for key, value in record.metadata.items()
                    if value
                }
            )

            chunks.append(
                TextChunk(
                    id=f"{document_key}:{index}",
                    document_id=record.id,
                    text=f"{record.title}\n{body}",
                    metadata=metadata,
                )
            )

            index += 1

        if end >= len(text):
            break

        start = max(end - overlap, start + 1)

    return chunks
