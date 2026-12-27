
import asyncio
import logging
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from atlas.api.deps import LLMServiceDep
from atlas.api.sse import sse_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatStreamIn(BaseModel):
    message: str = Field(min_length=1, max_length=10000)


@router.post("/stream")
async def stream_chat(
    payload: ChatStreamIn,
    request: Request,
    llm_service: LLMServiceDep,
) -> StreamingResponse:

    async def generate() -> AsyncGenerator[str, None]:
        try:
            yield sse_event("status", {"message": "Generating response..."})

            prompt = (
                "You are Atlas Copilot, an AI assistant. "
                "Answer clearly and helpfully.\n\n"
                f"User: {payload.message}"
            )

            async for token in llm_service.stream(
                prompt=prompt,
                max_tokens=1000,
            ):
                if await request.is_disconnected():
                    logger.info("Chat stream client disconnected")
                    return

                yield sse_event("token", {"text": token})

            yield sse_event("done", {"message": "Completed"})

        except asyncio.CancelledError:
            logger.info("Chat stream cancelled")
            raise

        except Exception:
            logger.exception("Chat streaming failed")
            yield sse_event(
                "error",
                {"message": "Unable to generate response. Please try again."},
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
