
import json
from pathlib import Path
from typing import Any

from atlas.llm.schemas import TicketSummary
from atlas.llm.service import LLMService
from atlas.prompts.loader import render_prompt


def load_golden_cases(path: Path) -> list[dict[str, Any]]:
    """Load and validate golden cases from a JSONL file."""
    cases: list[dict[str, Any]] = []

    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                case = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {exc}"
                ) from exc

            required = {"id", "input", "expected"}

            if not isinstance(case, dict) or not required.issubset(case):
                raise ValueError(
                    f"Missing required fields on line {line_number}."
                )

            if not isinstance(case["expected"], dict):
                raise ValueError(
                    f"Invalid expected data on line {line_number}."
                )

            cases.append(case)

    if not cases:
        raise ValueError("Golden dataset contains no test cases.")

    return cases


async def evaluate_case(
    case: dict[str, Any],
    service: LLMService,
    prompt_version: str,
    max_retries: int,
) -> dict[str, Any]:
    """Evaluate one golden case against expected classification."""
    import time

    prompt = render_prompt(
        task="summarize",
        version=prompt_version,
        ticket_text=case["input"],
    )

    start_time = time.perf_counter()

    try:
        result, response = await service.generate_structured(
            prompt=prompt,
            schema=TicketSummary,
            max_tokens=500,
            max_retries=max_retries,
        )

        latency_ms = (time.perf_counter() - start_time) * 1000
        expected = case["expected"]

        severity_match = (
            result.severity == expected["severity"]
        )

        category_match = (
            result.category.strip().casefold()
            == expected["category"].strip().casefold()
        )

        return {
            "id": case["id"],
            "success": True,
            "severity_match": severity_match,
            "category_match": category_match,
            "exact_match": severity_match and category_match,
            "latency_ms": round(latency_ms, 2),
            "cost_usd": response.cost_usd,
            "actual": result.model_dump(),
            "error": None,
        }

    except Exception as exc:
        latency_ms = (time.perf_counter() - start_time) * 1000

        return {
            "id": case["id"],
            "success": False,
            "severity_match": False,
            "category_match": False,
            "exact_match": False,
            "latency_ms": round(latency_ms, 2),
            "cost_usd": 0.0,
            "actual": None,
            "error": str(exc),
        }
