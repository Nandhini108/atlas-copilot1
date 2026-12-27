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

## Day 12 retrieval evaluation

Run `uv run python -m scripts.rag_evaluation` from `backend/` to compare
the v1 vector baseline with hybrid retrieval, reranking, and the final v2
query-rewritten pipeline. The curated corpus and questions live in
`tests/golden/rag_corpus.jsonl` and `tests/golden/rag_questions.jsonl`;
the measured report is written to `baselines/rag-v1-v2.json`.

The offline harness uses deterministic local hashed-token vectors so it can
run without API credentials or network calls. Context precision and recall
are document-label metrics. Faithfulness and answer relevance are explicitly
lexical proxies over expected evidence and retrieved context; they are not
LLM-judged answer metrics. The report therefore evidences retrieval lift on
this small curated set, not production-model quality. Re-evaluate with the
deployed embedding and answer models before production rollout. Retrieval
metadata filters are not authorization controls: enforce tenant/user access
on the server before passing corpus records into retrieval.