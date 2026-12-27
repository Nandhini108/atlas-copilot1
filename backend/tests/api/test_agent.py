from collections.abc import AsyncIterator, Sequence

from fastapi.testclient import TestClient

from atlas.agents.schemas import AgentStreamEvent, AgentTraceStep
from atlas.api.deps import DocumentStore, get_agent_service, get_store
from atlas.api.main import app
from atlas.ingest.schema import CorpusRecord


class FakeAgentService:
    async def stream(
        self,
        question: str | None,
        records: Sequence[CorpusRecord],
        run_id: str,
        resume: bool = False,
    ) -> AsyncIterator[AgentStreamEvent]:
        assert not resume
        assert run_id
        assert question == "What is 6 times 7?"
        yield AgentStreamEvent(
            kind="step",
            run_id="run-1",
            step=AgentTraceStep(
                step=1,
                action="calculator",
                summary="Calculating the requested expression.",
                tool_input="6 * 7",
                observation="Result: 42",
            ),
        )
        yield AgentStreamEvent(kind="token", run_id="run-1", text="42")
        yield AgentStreamEvent(
            kind="done",
            run_id="run-1",
            steps=1,
            cost_usd=0.001,
            stop_reason="final",
        )


def test_agent_stream_sends_live_steps_answer_and_run_summary() -> None:
    app.dependency_overrides[get_agent_service] = FakeAgentService
    app.dependency_overrides[get_store] = lambda: DocumentStore()

    try:
        with TestClient(app) as client:
            response = client.post(
                "/agent/stream",
                json={"question": "What is 6 times 7?"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: step" in response.text
    assert '"action": "calculator"' in response.text
    assert '"observation": "Result: 42"' in response.text
    assert "event: token" in response.text
    assert '"text": "42"' in response.text
    assert "event: done" in response.text
    assert '"stop_reason": "final"' in response.text
    assert '"run_id":' in response.text


def test_agent_stream_rejects_invalid_question() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/agent/stream",
            json={"question": ""},
        )

    assert response.status_code == 422


def test_agent_stream_requires_run_id_when_resuming() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/agent/stream",
            json={"resume": True},
        )

    assert response.status_code == 422
