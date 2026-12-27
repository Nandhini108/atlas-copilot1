
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from atlas.api.deps import (
    get_agent_service,
    get_conversation_memory,
    get_rag_service,
    get_settings,
)
from atlas.api.routes import agent, chat, documents, health, ingest, summarize
from atlas.api.routes import ask as ask_route


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()

    app.state.http = httpx.AsyncClient(
        base_url=settings.api_base_url,
        timeout=10.0,
    )

    try:
        yield
    finally:
        await app.state.http.aclose()
        get_agent_service.cache_clear()
        if get_rag_service.cache_info().currsize:
            await get_rag_service().close()
            get_rag_service.cache_clear()
        get_conversation_memory.cache_clear()


app = FastAPI(
    title="Atlas API",
    version=get_settings().version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(chat.router)
app.include_router(agent.router)
app.include_router(health.router)
app.include_router(documents.router)
app.include_router(ingest.router)
app.include_router(summarize.router)
app.include_router(ask_route.router)
