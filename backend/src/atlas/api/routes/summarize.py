import asyncio

from fastapi import APIRouter, HTTPException

from atlas.api.deps import LLMServiceDep, SettingsDep, StoreDep
from atlas.api.schemas import (
    SummarizeIn,
    SummarizeOut,
    TelemetryOut,
)
from atlas.llm.schemas import TicketSummary
from atlas.llm.service import BudgetExceededError, LLMOutputError
from atlas.llm.telemetry import Telemetry

router = APIRouter(tags=["summarize"])

telemetry_store = Telemetry()


@router.post("/summarize", response_model=SummarizeOut)
async def summarize_ticket(
    request: SummarizeIn,
    llm_service: LLMServiceDep,
    settings: SettingsDep,
    store: StoreDep,
) -> SummarizeOut:

    if request.text is not None:
        ticket_text = request.text
    else:
        if request.document_id is None:
            raise HTTPException(
                status_code=422,
                detail="Provide either text or document_id.",
            )

        document = store.get(request.document_id)

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found.",
            )

        ticket_text = document.text

    prompt = f"""
You are an IT support ticket classification assistant.

Analyze the following support ticket and return structured output.

Requirements:
- Severity must be low, medium, high, or urgent.
- Category must describe the main issue.
- Entities must identify relevant products, services, systems, or keywords.
- Summary must clearly describe the reported problem.
- Do not invent information that is not present in the ticket.

Support ticket:
{ticket_text}
"""

    record = telemetry_store.start(
        model=llm_service.provider.model,
        prompt_version="ticket-summary-v1",
    )

    try:
        async with asyncio.timeout(settings.openai_timeout):
            result, llm_response = await llm_service.generate_structured(
                prompt=prompt,
                schema=TicketSummary,
                max_tokens=500,
                max_retries=settings.llm_max_retries,
            )

        record.finish(
            input_tokens=llm_response.input_tokens,
            output_tokens=llm_response.output_tokens,
            cost_usd=llm_response.cost_usd,
            attempts=llm_response.attempts,
        )

        telemetry_response = TelemetryOut(
            request_id=record.request_id,
            model=record.model,
            prompt_version=record.prompt_version,
            started_at=record.started_at,
            outcome=record.outcome,
            attempts=record.attempts,
            input_tokens=record.input_tokens,
            output_tokens=record.output_tokens,
            cost_usd=record.cost_usd,
            latency_ms=record.latency_ms,
            error=record.error,
        )

        return SummarizeOut(
            summary=result,
            telemetry=telemetry_response,
        )
    except LLMOutputError as exc:
        record.fail(
            outcome="invalid_output",
            error=str(exc),
            attempts=exc.attempts,
        )
        raise HTTPException(
            status_code=502,
            detail="LLM returned invalid structured output after retries.",
        ) from exc
    except BudgetExceededError as exc:
        record.fail(
            outcome="cap_reached",
            error=str(exc),
            attempts=settings.llm_max_retries + 1,
        )
        raise HTTPException(
            status_code=429,
            detail="LLM request cost budget exceeded.",
        ) from exc

    except TimeoutError as exc:
        record.fail(
            outcome="timeout",
            error=str(exc),
            attempts=settings.llm_max_retries + 1,
        )
        raise HTTPException(
            status_code=504,
            detail="LLM request timed out.",
        ) from exc

    except Exception as exc:
        record.fail(
            outcome="invalid_output",
            error=str(exc),
            attempts=settings.llm_max_retries + 1,
        )
        raise HTTPException(
            status_code=502,
            detail="Unable to generate ticket summary.",
        ) from exc

    finally:
        telemetry_store.write(record)
