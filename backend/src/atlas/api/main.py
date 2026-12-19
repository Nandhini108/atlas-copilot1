
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from atlas.api.deps import get_settings
from atlas.api.routes import chat, documents, health, ingest, summarize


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
app.include_router(health.router)
app.include_router(documents.router)
app.include_router(ingest.router)
app.include_router(summarize.router)
