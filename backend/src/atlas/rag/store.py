from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.api.types import Where

from atlas.rag.chunking import TextChunk


@dataclass(frozen=True)
class SearchResult:
    id: str
    text: str
    metadata: Mapping[str, object]
    distance: float


class ChromaVectorStore:
    def __init__(self, path: Path | None) -> None:
        self._client = (
            chromadb.PersistentClient(path=str(path))
            if path is not None
            else chromadb.EphemeralClient()
        )
        self._collection = self._client.get_or_create_collection(
            name="atlas_corpus",
            metadata={"hnsw:space": "cosine"},
        )

    def indexed_documents(self) -> dict[str, str]:
        records = self._collection.get(include=["metadatas"])
        indexed: dict[str, str] = {}

        for metadata in records["metadatas"] or []:
            if metadata is None:
                continue

            document_id = metadata.get("document_id")
            fingerprint = metadata.get("fingerprint")

            if isinstance(document_id, str) and isinstance(fingerprint, str):
                indexed[document_id] = fingerprint

        return indexed

    def replace_document(
        self,
        document_id: str,
        chunks: list[TextChunk],
        embeddings: Sequence[Sequence[float]],
        fingerprint: str,
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Each chunk must have exactly one embedding.")

        old = self._collection.get(
            where={"document_id": document_id},
            include=["metadatas"],
        )
        old_ids = set(old["ids"])
        new_ids = {chunk.id for chunk in chunks}

        self._collection.upsert(
            ids=[chunk.id for chunk in chunks],
            embeddings=list(embeddings),
            documents=[chunk.text for chunk in chunks],
            metadatas=[
                {**chunk.metadata, "fingerprint": fingerprint}
                for chunk in chunks
            ],
        )

        stale_ids = old_ids - new_ids

        if stale_ids:
            self._collection.delete(ids=sorted(stale_ids))

    def delete_document(self, document_id: str) -> None:
        self._collection.delete(where={"document_id": document_id})

    def search(
        self,
        embedding: Sequence[float],
        limit: int,
        filters: dict[str, str],
    ) -> list[SearchResult]:
        count = self._collection.count()

        if count == 0:
            return []

        conditions: list[Where] = [
            {key: value}
            for key, value in filters.items()
        ]
        where: Where | None = None

        if len(conditions) == 1:
            where = conditions[0]
        elif conditions:
            where = {"$and": conditions}

        result = self._collection.query(
            query_embeddings=[embedding],
            n_results=min(limit, count),
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        documents_result = result["documents"]
        metadatas_result = result["metadatas"]
        distances_result = result["distances"]
        ids_result = result["ids"]

        if (
            documents_result is None
            or metadatas_result is None
            or distances_result is None
            or ids_result is None
        ):
            raise RuntimeError("Vector store omitted requested search results.")

        documents = documents_result[0] if documents_result else []
        metadatas = metadatas_result[0] if metadatas_result else []
        distances = distances_result[0] if distances_result else []
        ids = ids_result[0] if ids_result else []

        return [
            SearchResult(
                id=chunk_id,
                text=text,
                metadata=metadata or {},
                distance=float(distance),
            )
            for chunk_id, text, metadata, distance in zip(
                ids,
                documents,
                metadatas,
                distances,
                strict=True,
            )
            if text is not None
        ]
