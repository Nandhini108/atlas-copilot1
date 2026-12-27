from collections.abc import Sequence

import pytest
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from atlas.agents.graph import LangGraphAgentService
from atlas.agents.schemas import AgentDecision, AgentStreamEvent
from atlas.llm.base import LLMResponse


class FakeLLMService:
    def __init__(self, decisions: Sequence[AgentDecision]) -> None:
        self.decisions = list(decisions)
        self.calls = 0

    async def generate_structured(
        self,
        prompt: str,
        schema: type[AgentDecision],
        max_tokens: int,
        max_retries: int,
        request_cost_limit_usd: float,
    ) -> tuple[AgentDecision, LLMResponse]:
        self.calls += 1
        return self.decisions.pop(0), LLMResponse(
            text="",
            model="test",
            input_tokens=1,
            output_tokens=1,
            cost_usd=0.001,
        )


class FakeRagService:
    async def retrieve(self, *args: object, **kwargs: object) -> list[object]:
        raise AssertionError("This test should not search documents.")


def create_agent(
    llm: FakeLLMService,
    checkpointer: AsyncSqliteSaver,
) -> LangGraphAgentService:
    return LangGraphAgentService(
        llm_service=llm,  # type: ignore[arg-type]
        rag_service=FakeRagService(),  # type: ignore[arg-type]
        checkpointer=checkpointer,
    )


@pytest.mark.asyncio
async def test_graph_retries_a_failed_tool_step(tmp_path) -> None:
    llm = FakeLLMService(
        [
            AgentDecision(action="ticket_lookup", tool_input="missing"),
            AgentDecision(action="final", answer="No matching ticket was found."),
        ]
    )
    checkpoint_path = str(tmp_path / "agent.sqlite")
    async with AsyncSqliteSaver.from_conn_string(checkpoint_path) as checkpointer:
        await checkpointer.setup()
        agent = create_agent(llm, checkpointer)
        events = [
            event
            async for event in agent.stream(
                question="Check ticket missing",
                records=[],
                run_id="retry-run",
            )
        ]

    steps = [event.step for event in events if event.kind == "step"]
    assert [step.action for step in steps if step is not None] == [
        "ticket_lookup",
        "final",
    ]
    assert llm.calls == 2
    assert events[-1].kind == "done"
    assert events[-1].stop_reason == "final"


@pytest.mark.asyncio
async def test_graph_resumes_from_a_persisted_checkpoint(tmp_path) -> None:
    llm = FakeLLMService(
        [
            AgentDecision(action="calculator", tool_input="6 * 7"),
            AgentDecision(action="final", answer="The result is 42."),
        ]
    )
    checkpoint_path = str(tmp_path / "agent.sqlite")
    async with AsyncSqliteSaver.from_conn_string(checkpoint_path) as checkpointer:
        await checkpointer.setup()
        agent = create_agent(llm, checkpointer)
        run = agent.stream(
            question="What is 6 times 7?",
            records=[],
            run_id="resume-run",
        )
        first_event: AgentStreamEvent | None = None
        async for event in run:
            if event.kind == "step":
                first_event = event
                break
        await run.aclose()

        assert first_event is not None
        assert first_event.step is not None
        assert first_event.step.action == "calculator"

    async with AsyncSqliteSaver.from_conn_string(checkpoint_path) as checkpointer:
        await checkpointer.setup()
        resumed_agent = create_agent(llm, checkpointer)
        resumed_events = [
            event
            async for event in resumed_agent.stream(
                question=None,
                records=[],
                run_id="resume-run",
                resume=True,
            )
        ]

    assert llm.calls == 2
    assert resumed_events[-1].kind == "done"
    assert resumed_events[-1].stop_reason == "final"
    assert resumed_events[-1].steps == 2
    assert resumed_events[-1].cost_usd == pytest.approx(0.002)
    resumed_steps = [
        event.step.action
        for event in resumed_events
        if event.kind == "step" and event.step is not None
    ]
    assert resumed_steps == ["final"]
    assert any(
        event.kind == "token" and event.text == "The result is 42."
        for event in resumed_events
    )
