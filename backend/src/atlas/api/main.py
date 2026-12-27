from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from atlas.api.deps import (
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
        settings.agent_checkpoint_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        async with AsyncSqliteSaver.from_conn_string(
            str(settings.agent_checkpoint_path)
        ) as checkpointer:
            await checkpointer.setup()
            app.state.agent_checkpointer = checkpointer
            app.state.agent_service = None
            yield
    finally:
        await app.state.http.aclose()
        app.state.agent_service = None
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
