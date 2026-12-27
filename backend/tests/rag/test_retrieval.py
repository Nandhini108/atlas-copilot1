import re
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path

import pytest

from atlas.rag.evaluation import (
    build_report,
    evaluate_version,
    load_evaluation_data,
)
from atlas.rag.retrieval import bm25_scores, rewrite_query
from atlas.rag.service import RagService
from atlas.rag.store import ChromaVectorStore

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


class LocalTestEmbedder:
    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []

        for text in texts:
            vector = [0.0] * 384
            for token in TOKEN_PATTERN.findall(text.casefold()):
                index = int(sha256(token.encode()).hexdigest()[:8], 16) % 384
                vector[index] += 1.0
            vectors.append(vector)

        return vectors

    async def close(self) -> None:
        return None


def test_query_rewriting_expands_common_support_phrasing() -> None:
    rewritten = rewrite_query("I'm locked out and can't get into my account")

    assert "sign in" in rewritten
    assert "login" in rewritten
    assert "profile" in rewritten


def test_bm25_ranks_documents_with_matching_terms() -> None:
    scores = bm25_scores(
        "reset password account access",
        [
            "Reset your password to recover account access.",
            "Replace a damaged printer cartridge.",
        ],
    )

    assert scores[0] > scores[1]


@pytest.mark.asyncio
async def test_retrieval_stages_improve_curated_retrieval_metrics(
    tmp_path: Path,
) -> None:
    records, cases = load_evaluation_data()
    service = RagService(
        vector_store=ChromaVectorStore(tmp_path / "chroma"),
        embedder=LocalTestEmbedder(),
        llm_service=None,
        embedding_model="local-test-384",
    )

    try:
        versions = {
            version: await evaluate_version(
                service,
                records,
                cases,
                version=version,
                top_k=3,
            )
            for version in ("v1", "hybrid", "rerank", "v2")
        }
    finally:
        await service.close()

    assert versions["v2"]["metrics"]["context_recall"] >= versions["v1"]["metrics"][
        "context_recall"
    ]
    assert versions["v2"]["metrics"]["context_precision"] >= versions["v1"][
        "metrics"
    ]["context_precision"]
    assert len(versions["v2"]["case_results"]) == len(cases)

    report = build_report(versions, corpus_documents=len(records))
    assert report["dataset"]["questions"] == len(cases)
    assert report["lift"]["context_recall"]["percentage_point_lift"] > 0
    assert set(report["stage_lift"]) == {
        "v1_to_hybrid",
        "hybrid_to_rerank",
        "rerank_to_v2",
    }
