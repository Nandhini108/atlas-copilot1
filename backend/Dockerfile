
FROM python:3.13-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV PYTHONUNBUFFERED=1

COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
COPY backend/src ./src

RUN uv sync --frozen --no-dev

COPY data ./data
COPY backend/sources.yaml ./backend/sources.yaml
COPY backend/openapi.json ./backend/openapi.json

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app/src"

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "uvicorn", "atlas.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
