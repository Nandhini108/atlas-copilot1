import asyncio

from fastapi import APIRouter, HTTPException, status

from atlas.api.deps import RagServiceDep, SettingsDep, StoreDep
from atlas.api.schemas import AskRequest, AskResponse
from atlas.llm.service import BudgetExceededError, LLMOutputError
from atlas.rag.embeddings import EmbeddingConfigurationError
from atlas.rag.service import RagConfigurationError

router = APIRouter(tags=["ask"])


@router.post("/ask", response_model=AskResponse)
async def ask(
    request: AskRequest,
    rag_service: RagServiceDep,
    settings: SettingsDep,
    store: StoreDep,
) -> AskResponse:
    try:
        async with asyncio.timeout(settings.openai_timeout):
            result = await rag_service.ask(
                question=request.question,
                records=store.all_records(),
                top_k=request.top_k,
                source=request.source,
                kind=request.kind,
                metadata_filters=request.metadata_filters,
            )
    except EmbeddingConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except RagConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except BudgetExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="LLM request cost budget exceeded.",
        ) from exc
    except LLMOutputError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="LLM returned invalid structured output after retries.",
        ) from exc
    except TimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Document search or answer generation timed out.",
        ) from exc

    return AskResponse.model_validate(result.model_dump())
