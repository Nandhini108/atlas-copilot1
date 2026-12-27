import asyncio
import logging
from collections.abc import AsyncGenerator

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from atlas.api.deps import (
    ConversationMemoryDep,
    RagServiceDep,
    SettingsDep,
    StoreDep,
)
from atlas.api.schemas import AskRequest, AskResponse, AskStreamRequest
from atlas.api.sse import sse_event
from atlas.llm.service import BudgetExceededError, LLMOutputError
from atlas.rag.embeddings import EmbeddingConfigurationError
from atlas.rag.service import NO_ANSWER, RagConfigurationError

router = APIRouter(tags=["ask"])
logger = logging.getLogger(__name__)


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


@router.post("/ask/stream")
async def ask_stream(
    payload: AskStreamRequest,
    request: Request,
    rag_service: RagServiceDep,
    settings: SettingsDep,
    store: StoreDep,
    memory: ConversationMemoryDep,
) -> StreamingResponse:
    async def generate() -> AsyncGenerator[str, None]:
        yield sse_event("status", {"message": "Searching Atlas documents..."})

        try:
            async with asyncio.timeout(settings.openai_timeout):
                prepared = await rag_service.prepare_stream(
                    question=payload.question,
                    records=store.all_records(),
                    history=memory.history(payload.conversation_id),
                    top_k=payload.top_k,
                    source=payload.source,
                    kind=payload.kind,
                    metadata_filters=payload.metadata_filters,
                )
                citations = prepared["citations"]

                if await request.is_disconnected():
                    return

                yield sse_event(
                    "sources",
                    {
                        "citations": [
                            citation.model_dump(mode="json") for citation in citations
                        ]
                    },
                )

                answer = ""
                if not citations:
                    answer = NO_ANSWER
                    yield sse_event("token", {"text": answer})
                else:
                    yield sse_event(
                        "status",
                        {"message": "Generating response..."},
                    )
                    async for token in rag_service.stream_answer(prepared):
                        if await request.is_disconnected():
                            logger.info("RAG stream client disconnected")
                            return
                        answer += token
                        yield sse_event("token", {"text": token})

                memory.remember(payload.conversation_id, payload.question, answer)
                yield sse_event(
                    "done",
                    {"message": "Completed", "no_answer": answer.strip() == NO_ANSWER},
                )
        except TimeoutError:
            yield sse_event(
                "error",
                {"message": "Document search or answer generation timed out."},
            )
        except EmbeddingConfigurationError as exc:
            yield sse_event("error", {"message": str(exc)})
        except RagConfigurationError as exc:
            yield sse_event("error", {"message": str(exc)})
        except Exception:
            logger.exception("Grounded RAG streaming failed")
            yield sse_event(
                "error",
                {"message": "Unable to generate a document-grounded answer."},
            )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
