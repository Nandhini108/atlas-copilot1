import argparse
import asyncio
import json
import re
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path

from atlas.rag.evaluation import (
    CASE_FILE,
    CORPUS_FILE,
    build_report,
    evaluate_version,
    load_evaluation_data,
)
from atlas.rag.service import RagService
from atlas.rag.store import ChromaVectorStore

BACKEND_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = BACKEND_ROOT / "baselines" / "rag-v1-v2.json"
TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


class LocalHashEmbedder:
    """Deterministic local vectors for repeatable retrieval-only evaluation."""

    def __init__(self, dimensions: int = 384) -> None:
        self._dimensions = dimensions

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []

        for text in texts:
            tokens = TOKEN_PATTERN.findall(text.casefold())
            features = tokens + [
                f"{left}_{right}"
                for left, right in zip(tokens, tokens[1:], strict=False)
            ]
            vector = [0.0] * self._dimensions

            for feature in features:
                digest = sha256(feature.encode("utf-8")).digest()
                index = int.from_bytes(digest[:4], "big") % self._dimensions
                sign = 1.0 if digest[4] % 2 else -1.0
                vector[index] += sign

            vectors.append(vector)

        return vectors

    async def close(self) -> None:
        return None


async def run_evaluation(
    output: Path = DEFAULT_OUTPUT,
    corpus_path: Path = CORPUS_FILE,
    cases_path: Path = CASE_FILE,
    top_k: int = 3,
) -> dict[str, object]:
    records, cases = load_evaluation_data(corpus_path, cases_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    service = RagService(
        vector_store=ChromaVectorStore(None),
        embedder=LocalHashEmbedder(),
        llm_service=None,
        embedding_model="local-hash-384",
    )

    try:
        versions = {
            version: await evaluate_version(
                service,
                records,
                cases,
                version=version,
                top_k=top_k,
            )
            for version in ("v1", "hybrid", "rerank", "v2")
        }
        report = build_report(
            versions,
            corpus_documents=len(records),
        )
        output.write_text(
            json.dumps(report, indent=2) + "\n",
            encoding="utf-8",
        )
    finally:
        await service.close()

    for metric, result in report["lift"].items():
        print(
            f"{metric}: "
            f"{result['v1']:.2%} -> {result['v2']:.2%} "
            f"({result['percentage_point_lift']:+.2f} pp)"
        )
    print(f"Report: {output}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare Atlas RAG v1 and v2 retrieval metrics offline."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--corpus", type=Path, default=CORPUS_FILE)
    parser.add_argument("--cases", type=Path, default=CASE_FILE)
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()

    if args.top_k < 1:
        parser.error("--top-k must be greater than zero.")

    asyncio.run(
        run_evaluation(
            output=args.output,
            corpus_path=args.corpus,
            cases_path=args.cases,
            top_k=args.top_k,
        )
    )


if __name__ == "__main__":
    main()
