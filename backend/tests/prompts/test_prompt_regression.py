
import json
import os
from pathlib import Path

import pytest

from atlas.llm.fake import FakeLLM
from atlas.llm.service import LLMService
from atlas.prompts.regression import (
    evaluate_case,
    load_golden_cases,
)

BACKEND_ROOT = Path(__file__).resolve().parents[2]
BASELINE_FILE = BACKEND_ROOT / "baselines" / "summarize.json"


def test_load_golden_cases() -> None:
    path = (
        Path(__file__).resolve().parents[1]
        / "golden"
        / "summarize.jsonl"
    )

    cases = load_golden_cases(path)

    assert len(cases) >= 15
    assert cases[0]["id"] == "SUM001"


@pytest.mark.asyncio
async def test_evaluation_scores_matching_output() -> None:
    case = {
        "id": "TEST001",
        "input": "Users cannot connect to VPN.",
        "expected": {
            "severity": "high",
            "category": "VPN Authentication Issue",
        },
    }

    service = LLMService(provider=FakeLLM())

    result = await evaluate_case(
        case=case,
        service=service,
        prompt_version="v1",
        max_retries=2,
    )

    assert result["success"] is True
    assert result["severity_match"] is True
    assert result["category_match"] is True
    assert result["exact_match"] is True
    assert result["latency_ms"] >= 0
    assert result["cost_usd"] >= 0


@pytest.mark.golden
@pytest.mark.asyncio
async def test_real_model_prompt_regression() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY is required for real-model evaluation.")

    from scripts.prompt_regression import run_evaluation

    baseline = json.loads(
        BASELINE_FILE.read_text(encoding="utf-8")
    )

    report = await run_evaluation(
        prompt_version="v1",
        output_path=BACKEND_ROOT / "baselines" / "summarize-golden-test.json",
    )

    assert report["completed"] is True
    assert report["evaluated_cases"] == report["total_cases"]

    # Allow a 3-percentage-point accuracy tolerance.
    tolerance = 0.03

    assert (
        report["severity_accuracy"]
        >= baseline["severity_accuracy"] - tolerance
    )

    assert (
        report["category_accuracy"]
        >= baseline["category_accuracy"] - tolerance
    )

    assert (
        report["exact_match_accuracy"]
        >= baseline["exact_match_accuracy"] - tolerance
    )
