from fastapi import APIRouter, HTTPException

from atlas.api.deps import LLMServiceDep, SettingsDep
from atlas.api.schemas import SummarizeRequest
from atlas.llm.schemas import TicketSummary
from atlas.llm.service import BudgetExceededError

router = APIRouter(tags=["summarize"])


@router.post("/summarize", response_model=TicketSummary)
async def summarize_ticket(
    request: SummarizeRequest,
    llm_service: LLMServiceDep,
    settings: SettingsDep,
) -> TicketSummary:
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
{request.ticket_text}
"""

    try:
        result, _ = await llm_service.generate_structured(
            prompt=prompt,
            schema=TicketSummary,
            max_tokens=500,
            max_retries=settings.llm_max_retries,
        )
        return result

    except BudgetExceededError as exc:
        raise HTTPException(
            status_code=429,
            detail="LLM request cost budget exceeded.",
        ) from exc

    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="LLM request timed out.",
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to generate ticket summary.",
        ) from exc
