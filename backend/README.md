# Atlas Copilot - Backend

Python backend for the Atlas Copilot application.

## Technology Stack

- Python 3.12+
- FastAPI
- Pydantic
- OpenAI SDK
- uv
- pytest
- Ruff

## Project Structure

- `src/atlas/` - Backend application source
- `tests/` - Backend test cases
- `playground/` - Learning and experimentation scripts
- `sources.yaml` - Data source configuration
- `openapi.json` - API specification
- `Dockerfile` - Backend container configuration

## Grounded document Q&A

`POST /ask` answers questions using the ingested Atlas corpus and returns
citation numbers, source titles, excerpts, and scores. The first request
embeds and indexes the current document store in a local Chroma collection;
changed records are re-indexed automatically. The default Chroma directory is
`data/chroma` relative to the backend process working directory and can be
changed with `ATLAS_CHROMA_PERSIST_DIR`.

Configure `OPENAI_API_KEY` for embeddings and answer generation. Embeddings
default to `text-embedding-3-small`; set `OPENAI_EMBEDDING_MODEL` to change the
model. Requests may filter by source, record kind, and corpus metadata.
When retrieval finds no sufficiently relevant source, the endpoint abstains
and returns an empty citations list.