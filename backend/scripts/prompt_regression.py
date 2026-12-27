
import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from atlas.api.deps import Settings
from atlas.llm.openai_provider import OpenAIProvider
from atlas.llm.service import LLMService
from atlas.prompts.regression import (
    evaluate_case,
    load_golden_cases,
)

BACKEND_ROOT = Path(__file__).resolve().parents[1]

GOLDEN_FILE = (
    BACKEND_ROOT / "tests" / "golden" / "summarize.jsonl"
)

DEFAULT_OUTPUT = (
    BACKEND_ROOT / "baselines" / "summarize.json"
)


def calculate_metrics(
    results: list[dict[str, Any]],
) -> dict[str, Any]:
    total = len(results)

    if total == 0:
        return {
            "severity_accuracy": 0.0,
            "category_accuracy": 0.0,
            "exact_match_accuracy": 0.0,
            "average_latency_ms": 0.0,
            "total_cost_usd": 0.0,
        }

    return {
        "severity_accuracy": round(
            sum(item["severity_match"] for item in results) / total,
            4,
        ),
        "category_accuracy": round(
            sum(item["category_match"] for item in results) / total,
            4,
        ),
        "exact_match_accuracy": round(
            sum(item["exact_match"] for item in results) / total,
            4,
        ),
        "average_latency_ms": round(
            sum(item["latency_ms"] for item in results) / total,
            2,
        ),
        "total_cost_usd": round(
            sum(item["cost_usd"] for item in results),
            8,
        ),
    }


def save_report(
    output_path: Path,
    prompt_version: str,
    model: str,
    total_cases: int,
    results: list[dict[str, Any]],
    completed: bool,
) -> dict[str, Any]:
    metrics = calculate_metrics(results)

    report = {
        "prompt_version": f"ticket-summary-{prompt_version}",
        "model": model,
        "total_cases": total_cases,
        "evaluated_cases": len(results),
        "completed": completed,
        **metrics,
        "results": results,
    }

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    return report


async def run_evaluation(
    prompt_version: str = "v1",
    output_path: Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:

    settings = Settings()

    if not settings.openai_api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not configured."
        )

    cases = load_golden_cases(GOLDEN_FILE)

    provider = OpenAIProvider(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        timeout=settings.openai_timeout,
    )

    service = LLMService(
        provider=provider,
        max_request_cost_usd=settings.llm_max_request_cost_usd,
        input_cost_per_1m_usd=settings.llm_input_cost_per_1m_usd,
        output_cost_per_1m_usd=settings.llm_output_cost_per_1m_usd,
    )

    results: list[dict[str, Any]] = []
    completed = False

    try:
        for index, case in enumerate(cases, start=1):
            print(
                f"\nEvaluating {index}/{len(cases)}: {case['id']}",
                flush=True,
            )

            result = await evaluate_case(
                case=case,
                service=service,
                prompt_version=prompt_version,
                max_retries=settings.llm_max_retries,
            )

            results.append(result)

            print(
                f"Result: exact_match={result['exact_match']}, "
                f"latency={result['latency_ms']} ms",
                flush=True,
            )

            # Save progress after every completed case.
            save_report(
                output_path=output_path,
                prompt_version=prompt_version,
                model=settings.openai_model,
                total_cases=len(cases),
                results=results,
                completed=False,
            )

        completed = True

    except KeyboardInterrupt:
        print(
            "\nEvaluation interrupted. "
            "Saving completed results.",
            flush=True,
        )

    finally:
        await provider.close()

        report = save_report(
            output_path=output_path,
            prompt_version=prompt_version,
            model=settings.openai_model,
            total_cases=len(cases),
            results=results,
            completed=completed,
        )

    print("\nPrompt Regression Summary")
    print("-------------------------")
    print(f"Prompt version: {report['prompt_version']}")
    print(f"Model: {report['model']}")
    print(
        f"Evaluated: {report['evaluated_cases']}"
        f"/{report['total_cases']}"
    )
    print(
        f"Severity accuracy: "
        f"{report['severity_accuracy']:.2%}"
    )
    print(
        f"Category accuracy: "
        f"{report['category_accuracy']:.2%}"
    )
    print(
        f"Exact match accuracy: "
        f"{report['exact_match_accuracy']:.2%}"
    )
    print(
        f"Average latency: "
        f"{report['average_latency_ms']:.2f} ms"
    )
    print(
        f"Total cost: "
        f"${report['total_cost_usd']:.8f}"
    )
    print(f"Completed: {report['completed']}")
    print(f"Report: {output_path}")

    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Atlas Copilot prompt regression evaluator."
    )

    parser.add_argument(
        "--version",
        default="v1",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
    )

    args = parser.parse_args()

    asyncio.run(
        run_evaluation(
            prompt_version=args.version,
            output_path=args.output,
        )
    )


if __name__ == "__main__":
    main()
