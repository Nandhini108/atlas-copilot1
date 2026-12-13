# Atlas Copilot

## Overview

Atlas Copilot is an enterprise support and knowledge assistant designed to ingest support tickets and documents, answer user questions with relevant citations, and eventually perform tasks through a team of AI agents.

This project is being developed incrementally as part of the Agentic AI training programme.

## Technology Stack

- Python 3.12+
- uv – Python package and environment management
- Ruff – Linting and formatting
- pytest – Unit testing
- FastAPI – Planned API layer
- React – Planned frontend

## Project Structure

```text
atlas-copilot1/
├── src/
│   └── atlas/
│       ├── __init__.py
│       └── cli.py
├── tests/
│   └── test_cli.py
├── pyproject.toml
├── uv.lock
└── README.md
```

## Prerequisites

- Python 3.12 or later
- uv
- Git

## Setup

Clone the repository:

```bash
git clone https://github.com/Nandhini108/atlas-copilot1.git
cd atlas-copilot1
```

Synchronize the project environment:

```bash
uv sync
```

## Run the Application

```bash
uv run atlas --version
```

## Code Quality Checks

Run Ruff linting:

```bash
uv run ruff check .
```

Check formatting:

```bash
uv run ruff format --check .
```

Format the code:

```bash
uv run ruff format .
```

## Run Tests

```bash
uv run pytest -v
```

## Architecture

The application will evolve through the following layers:

- **Data ingestion:** Import support tickets and knowledge documents.
- **Domain models:** Define typed business entities.
- **API layer:** Expose application functionality through REST APIs.
- **LLM integration:** Generate structured AI responses.
- **RAG:** Retrieve relevant knowledge and provide citations.
- **Agent layer:** Coordinate AI agents to execute tasks.
- **Frontend:** Provide a React-based user interface.

Architecture will be expanded as these components are implemented.

## Development Status

- [x] Python project scaffolding
- [x] uv environment setup
- [x] Ruff configuration
- [x] CLI version command
- [x] Initial pytest test
- [ ] Domain models and custom exceptions
- [ ] Data ingestion and API integration
- [ ] LLM integration
- [ ] RAG and agent implementation
- [ ] Frontend integration
