# Atlas Copilot

An enterprise support and knowledge assistant designed to ingest support tickets and documents, answer user questions with relevant citations, and eventually perform tasks through a team of AI agents.

Developed incrementally as part of the Agentic AI training programme.

## Technology Stack

### Backend
- Python 3.13+
- FastAPI
- Pydantic
- OpenAI SDK
- LangChain LCEL
- LangSmith tracing (opt-in)
- uv
- pytest
- Ruff

### Frontend
- React
- TypeScript
- Vite

## Repository Structure

```text
atlas-copilot1/
├── backend/
│   ├── src/atlas/       # Python application
│   ├── tests/           # Backend tests
│   ├── playground/      # Experiments
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── Dockerfile
│   ├── sources.yaml
│   └── README.md
├── frontend/            # React application
├── data/                # Local backend data
├── .env                 # Environment variables
├── .venv/               # Python environment
└── README.md
```

## Prerequisites

- Python 3.12+
- uv
- Node.js 22+
- npm
- Docker Desktop
- Git

## Backend Setup

Run these commands from the repository root:

```bash
UV_PROJECT_ENVIRONMENT=.venv uv sync --project backend
```

Run the backend API:

```bash
UV_PROJECT_ENVIRONMENT=.venv uv run --project backend uvicorn atlas.api.main:app --reload
```

API documentation: http://localhost:8000/docs

The Day 13 grounded chat endpoint streams answers with bounded, process-local
conversation history; its client-generated conversation ID is not an
authorization boundary. LangSmith tracing is opt-in. To enable it, configure
`LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, and `LANGSMITH_PROJECT` in the
backend environment. Traces can include user questions and retrieved document
excerpts; enable tracing only when that data is approved for external processing.

The chat UI uses `/agent/stream`, a checkpointed LangGraph ReAct workflow with
knowledge search, exact-ID ticket lookup, and a restricted arithmetic
calculator. Runs are limited by `ATLAS_AGENT_MAX_STEPS` (default 5) and the
configured `ATLAS_LLM_MAX_REQUEST_COST_USD`. SQLite checkpoints are stored at
`ATLAS_AGENT_CHECKPOINT_PATH` (default `data/agent-checkpoints.sqlite`); after
stopping or losing a stream, use **Resume** to continue a run from its last
tool-step checkpoint. Run IDs identify checkpoints but are not an
authorization boundary. The live decision log shows public tool actions and
observations, not private chain-of-thought; tool inputs and observations may
include ticket or document data.

## Backend Testing

```bash
UV_PROJECT_ENVIRONMENT=.venv uv run --project backend pytest -v
```

## Backend Code Quality

```bash
UV_PROJECT_ENVIRONMENT=.venv uv run --project backend ruff check backend/src backend/tests
```

```bash
UV_PROJECT_ENVIRONMENT=.venv uv run --project backend ruff format --check backend/src backend/tests
```

## Docker

Build the backend image from the repository root:

```bash
docker build -f backend/Dockerfile -t atlas-backend .
```

Run the backend:

```bash
docker run -d --name atlas-backend-container -p 8001:8000 --env-file .env atlas-backend
```

## Frontend Setup

Frontend setup and development instructions will be added as the React application is implemented.

## Development Roadmap

- [x] Python project setup
- [x] Backend API foundation
- [x] LLM integration
- [x] Backend test suite
- [ ] React frontend
- [ ] RAG implementation
- [ ] Agent orchestration
- [ ] Full-stack integration
- [ ] Production deployment