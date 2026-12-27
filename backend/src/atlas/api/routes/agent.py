import asyncio
import logging
from collections.abc import AsyncGenerator
from uuid import uuid4

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from atlas.api.deps import AgentServiceDep, SettingsDep, StoreDep
from atlas.api.schemas import AgentStreamRequest
from atlas.api.sse import sse_event

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/stream")
async def stream_agent(
    payload: AgentStreamRequest,
    request: Request,
    agent_service: AgentServiceDep,
    settings: SettingsDep,
    store: StoreDep,
) -> StreamingResponse:
    async def generate() -> AsyncGenerator[str, None]:
        run_id = str(payload.run_id or uuid4())
        yield sse_event(
            "status",
            {
                "message": (
                    "Resuming agent run..."
                    if payload.resume
                    else "Planning stateful agent run..."
                ),
                "run_id": run_id,
            },
        )

        try:
            async with asyncio.timeout(
                settings.openai_timeout * settings.agent_max_steps
            ):
                async for event in agent_service.stream(
                    question=payload.question,
                    records=store.all_records(),
                    run_id=run_id,
                    resume=payload.resume,
                ):
                    if await request.is_disconnected():
                        logger.info("Agent stream client disconnected")
                        return
                    if event.kind == "step" and event.step is not None:
                        yield sse_event(
                            "step",
                            event.step.model_dump(mode="json"),
                        )
                    elif event.kind == "token":
                        yield sse_event("token", {"text": event.text or ""})
                    elif event.kind == "done":
                        yield sse_event(
                            "done",
                            {
                                "run_id": event.run_id,
                                "steps": event.steps,
                                "cost_usd": event.cost_usd,
                                "stop_reason": event.stop_reason,
                                "citations": [
                                    citation.model_dump(mode="json")
                                    for citation in event.citations
                                ],
                            },
                        )
        except TimeoutError:
            yield sse_event(
                "error",
                {"message": "The agent exceeded its request time limit."},
            )
        except asyncio.CancelledError:
            logger.info("Agent stream cancelled")
            raise
        except Exception:
            logger.exception("Agent run failed")
            yield sse_event(
                "error",
                {"message": "Unable to complete the agent run."},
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
