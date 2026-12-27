from collections.abc import AsyncIterator, Sequence
from typing import TypeVar

import pytest
from pydantic import BaseModel

from atlas.agents.service import AgentService
from atlas.ingest.schema import CorpusRecord
from atlas.llm.base import LLMProvider, LLMResponse
from atlas.llm.service import LLMService
from atlas.rag.schemas import AskCitationCandidate

T = TypeVar("T", bound=BaseModel)


class ScriptedProvider(LLMProvider):
    def __init__(
        self,
        decisions: list[dict[str, str]],
        input_tokens: list[int] | None = None,
    ) -> None:
        self.decisions = decisions
        self.input_tokens = input_tokens or [1000] * len(decisions)
        self.prompts: list[str] = []

    @property
    def model(self) -> str:
        return "scripted"

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
    ) -> LLMResponse:
        raise AssertionError("The agent should request structured decisions.")

    async def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        max_tokens: int = 500,
    ) -> tuple[T, LLMResponse]:
        self.prompts.append(prompt)
        decision = schema.model_validate(self.decisions.pop(0))
        return decision, LLMResponse(
            text="",
            model=self.model,
            input_tokens=self.input_tokens.pop(0),
            output_tokens=0,
        )

    async def stream(
        self,
        prompt: str,
        max_tokens: int = 1000,
    ) -> AsyncIterator[str]:
        if False:
            yield ""
        raise AssertionError("The agent should not stream its decisions.")


class FakeKnowledgeSearch:
    async def retrieve(
        self,
        question: str,
        records: Sequence[CorpusRecord],
        top_k: int = 4,
        source: str | None = None,
        kind: str | None = None,
        metadata_filters: dict[str, str] | None = None,
        version: str = "v2",
    ) -> list[AskCitationCandidate]:
        assert question == "How do I connect to VPN?"
        assert kind == "document"
        return [
            AskCitationCandidate(
                number=1,
                document_id="kb:vpn#1",
                title="VPN guide",
                source="markdown",
                excerpt="Use the Atlas Secure client.",
                score=0.92,
            )
        ]


def create_agent(
    decisions: list[dict[str, str]],
    input_tokens: list[int] | None = None,
    max_steps: int = 5,
) -> tuple[AgentService, ScriptedProvider]:
    provider = ScriptedProvider(decisions, input_tokens)
    service = AgentService(
        llm_service=LLMService(provider),
        rag_service=FakeKnowledgeSearch(),
        max_steps=max_steps,
    )
    return service, provider


@pytest.mark.asyncio
async def test_react_run_uses_three_tools_and_streams_full_decision_log() -> None:
    service, _ = create_agent(
        [
            {"action": "knowledge_search", "tool_input": "How do I connect to VPN?"},
            {"action": "ticket_lookup", "tool_input": "55"},
            {"action": "calculator", "tool_input": "6 * 7"},
            {
                "action": "final",
                "answer": (
                    "The guide says Atlas Secure [1]. Ticket 55 is open [2]. "
                    "The result is 42."
                ),
            },
        ]
    )
    records = [
        CorpusRecord(
            id="ticket:55",
            source="csv",
            kind="ticket",
            title="VPN access issue",
            text="Ticket 55 requests VPN access.",
        )
    ]

    events = [
        event
        async for event in service.stream(
            question="Find the VPN guide, ticket 55, and calculate 6 times 7.",
            records=records,
        )
    ]
    steps = [event.step for event in events if event.kind == "step"]
    done = next(event for event in events if event.kind == "done")

    assert [step.action for step in steps if step is not None] == [
        "knowledge_search",
        "ticket_lookup",
        "calculator",
        "final",
    ]
    assert steps[2] is not None and steps[2].observation == "Result: 42"
    assert done.stop_reason == "final"
    assert [citation.number for citation in done.citations] == [1, 2]
    assert [event.text for event in events if event.kind == "token"] == [
        "The guide says Atlas Secure [1]. Ticket 55 is open [2]. The result is 42."
    ]


@pytest.mark.asyncio
async def test_cost_guard_stops_before_requesting_another_decision() -> None:
    service, provider = create_agent(
        [{"action": "calculator", "tool_input": "1 + 1"}],
        input_tokens=[50000],
    )

    events = [
        event
        async for event in service.stream(
            question="Calculate 1 + 1.",
            records=[],
        )
    ]
    done = next(event for event in events if event.kind == "done")
    steps = [event.step for event in events if event.kind == "step"]

    assert len(provider.prompts) == 1
    assert done.stop_reason == "cost_budget"
    assert done.cost_usd == pytest.approx(0.02)
    assert steps[-1] is not None and steps[-1].action == "guard"


@pytest.mark.asyncio
async def test_step_budget_stops_repeated_nonfinal_decisions() -> None:
    service, provider = create_agent(
        [{"action": "calculator", "tool_input": "2 + 2"}] * 2,
        max_steps=2,
    )

    events = [
        event
        async for event in service.stream(
            question="Calculate 2 + 2.",
            records=[],
        )
    ]
    done = next(event for event in events if event.kind == "done")
    steps = [event.step for event in events if event.kind == "step"]

    assert len(provider.prompts) == 2
    assert done.stop_reason == "step_limit"
    assert any(step is not None and step.action == "guard" for step in steps)
    assert "Repeated tool request blocked" in [
        step.summary for step in steps if step is not None
    ]
