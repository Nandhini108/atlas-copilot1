import json
import re
import time
from pathlib import Path
from typing import Any, Literal

from atlas.ingest.schema import CorpusRecord
from atlas.rag.retrieval import tokenize
from atlas.rag.service import RagService

CASE_FILE = (
    Path(__file__).resolve().parents[3]
    / "tests"
    / "golden"
    / "rag_questions.jsonl"
)
CORPUS_FILE = (
    Path(__file__).resolve().parents[3]
    / "tests"
    / "golden"
    / "rag_corpus.jsonl"
)
TOKEN_RE = re.compile(r"[a-z0-9]+")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON in {path} line {line_number}: {exc}"
                ) from exc

            if not isinstance(row, dict):
                raise ValueError(
                    f"Expected a JSON object in {path} line {line_number}."
                )

            rows.append(row)

    if not rows:
        raise ValueError(f"Evaluation file is empty: {path}")

    return rows


def load_evaluation_data(
    corpus_path: Path = CORPUS_FILE,
    cases_path: Path = CASE_FILE,
) -> tuple[list[CorpusRecord], list[dict[str, Any]]]:
    records = [
        CorpusRecord.model_validate(row)
        for row in load_jsonl(corpus_path)
    ]
    cases = load_jsonl(cases_path)
    known_ids = {record.id for record in records}

    for case in cases:
        required = {
            "id",
            "question",
            "expected_document_ids",
            "expected_answer_terms",
        }

        if not required.issubset(case):
            raise ValueError(
                f"Evaluation case is missing fields: {case.get('id', '<unknown>')}"
            )

        if not isinstance(case["expected_document_ids"], list):
            raise ValueError(
                f"Expected document IDs must be a list in case {case['id']}."
            )

        unknown_ids = set(case["expected_document_ids"]) - known_ids

        if unknown_ids:
            raise ValueError(
                f"Unknown expected document IDs in {case['id']}: "
                f"{sorted(unknown_ids)}"
            )

    return records, cases


def score_case(
    case: dict[str, Any],
    retrieved: list[dict[str, Any]],
) -> dict[str, float | int | str]:
    expected_ids = set(case["expected_document_ids"])
    retrieved_ids = [item["document_id"] for item in retrieved]
    retrieved_set = set(retrieved_ids)
    relevant_ids = retrieved_set & expected_ids
    expected_count = len(expected_ids)
    precision = len(relevant_ids) / len(retrieved_ids) if retrieved_ids else 0.0
    recall = len(relevant_ids) / expected_count if expected_count else float(
        not retrieved_ids
    )

    evidence = " ".join(
        item["excerpt"]
        for item in retrieved
        if item["document_id"] in expected_ids
    ).casefold()
    answer_terms = case["expected_answer_terms"]
    covered_terms = sum(term.casefold() in evidence for term in answer_terms)
    faithfulness_proxy = covered_terms / len(answer_terms) if answer_terms else 1.0

    query_tokens = set(tokenize(case["question"]))
    evidence_tokens = set(tokenize(" ".join(item["excerpt"] for item in retrieved)))
    relevance_proxy = (
        len(query_tokens & evidence_tokens) / len(query_tokens)
        if query_tokens
        else 1.0
    )

    return {
        "case_id": case["id"],
        "context_precision": round(precision, 4),
        "context_recall": round(recall, 4),
        "faithfulness_proxy": round(faithfulness_proxy, 4),
        "answer_relevance_proxy": round(relevance_proxy, 4),
        "retrieved_relevant_documents": len(relevant_ids),
        "expected_documents": expected_count,
        "retrieved_documents": len(retrieved_ids),
        "retrieved_document_ids": retrieved_ids,
        "retrieved_scores": [
            round(float(item["score"]), 4)
            for item in retrieved
        ],
    }


def aggregate_metrics(
    rows: list[dict[str, float | int | str]],
) -> dict[str, float]:
    metric_names = (
        "context_precision",
        "context_recall",
        "faithfulness_proxy",
        "answer_relevance_proxy",
    )
    return {
        name: round(
            sum(float(row[name]) for row in rows) / len(rows),
            4,
        )
        for name in metric_names
    }


async def evaluate_version(
    service: RagService,
    records: list[CorpusRecord],
    cases: list[dict[str, Any]],
    version: Literal["v1", "hybrid", "rerank", "v2"],
    top_k: int = 3,
) -> dict[str, Any]:
    await service.index(records)
    case_results: list[dict[str, float | int | str]] = []
    elapsed_ms = 0.0

    for case in cases:
        started = time.perf_counter()
        retrieved = await service.retrieve(
            question=case["question"],
            records=records,
            top_k=top_k,
            version=version,
        )
        elapsed_ms += (time.perf_counter() - started) * 1000
        retrieved_rows: list[dict[str, Any]] = [
            item.model_dump()
            for item in retrieved
        ]
        case_results.append(
            score_case(
                case,
                retrieved_rows,
            )
        )

    return {
        "version": version,
        "top_k": top_k,
        "cases": len(cases),
        "metrics": aggregate_metrics(case_results),
        "average_retrieval_latency_ms": round(
            elapsed_ms / len(cases),
            2,
        ),
        "case_results": case_results,
    }


def compare_versions(
    baseline: dict[str, Any],
    candidate: dict[str, Any],
) -> dict[str, dict[str, float]]:
    lift: dict[str, dict[str, float]] = {}

    for metric, baseline_score in baseline["metrics"].items():
        candidate_score = candidate["metrics"][metric]
        delta = round(candidate_score - baseline_score, 4)
        lift[metric] = {
            "v1": baseline_score,
            "v2": candidate_score,
            "absolute_lift": delta,
            "percentage_point_lift": round(delta * 100, 2),
        }

    return lift


def build_report(
    versions: dict[str, dict[str, Any]],
    corpus_documents: int,
) -> dict[str, Any]:
    stage_order = ("v1", "hybrid", "rerank", "v2")
    baseline = versions["v1"]
    candidate = versions["v2"]
    stage_lift = {
        f"{previous}_to_{current}": compare_versions(
            versions[previous],
            versions[current],
        )
        for previous, current in zip(
            stage_order,
            stage_order[1:],
            strict=False,
        )
    }

    return {
        "report_version": 1,
        "evaluation_type": "offline deterministic retrieval benchmark",
        "embedding_model": "local hashed-token vectors (no external API calls)",
        "dataset": {
            "corpus_documents": corpus_documents,
            "questions": baseline["cases"],
            "top_k": baseline["top_k"],
        },
        "versions": versions,
        "lift": compare_versions(baseline, candidate),
        "stage_lift": stage_lift,
        "metric_notes": {
            "context_precision": (
                "Fraction of retrieved document IDs labeled relevant."
            ),
            "context_recall": (
                "Fraction of expected relevant document IDs retrieved."
            ),
            "faithfulness_proxy": (
                "Expected answer-term coverage in retrieved relevant passages; "
                "not an LLM faithfulness judge."
            ),
            "answer_relevance_proxy": (
                "Question-token coverage in retrieved passages; not a generated "
                "answer relevance judge."
            ),
            "limitations": (
                "This reproducible offline benchmark isolates retrieval changes. "
                "It does not call the answer model, measure production embeddings, "
                "or prove live answer quality. Validate v2 with the deployed "
                "embedding and answer models before production rollout."
            ),
        },
    }
