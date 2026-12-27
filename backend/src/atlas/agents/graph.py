import operator
from collections.abc import AsyncIterator, Sequence
from typing import Annotated, Literal, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime

from atlas.agents.schemas import (
    AgentAction,
    AgentDecision,
    AgentStreamEvent,
    AgentTraceStep,
    TraceAction,
)
from atlas.agents.service import (
    MAX_OBSERVATION_LENGTH,
    NO_ANSWER,
    AgentService,
    KnowledgeSearch,
)
from atlas.ingest.schema import CorpusRecord
from atlas.llm.service import BudgetExceededError, LLMService
from atlas.rag.schemas import Citation

MAX_TOOL_RETRIES = 1
GraphAction = AgentAction | Literal["guard"]


class AgentContext(TypedDict):
    records: Sequence[CorpusRecord]


class AgentState(TypedDict, total=False):
    question: str
    action: GraphAction
    tool_input: str
    answer: str
    observation: str
    tool_error: bool
    retry_count: int
    step_count: int
    max_steps: int
    cost_usd: float
    cost_budget_usd: float
    stop_reason: str
    seen_tool_calls: list[str]
    citations: list[dict[str, object]]
    trace: Annotated[list[dict[str, object]], operator.add]


class LangGraphAgentService:
    def __init__(
        self,
        llm_service: LLMService,
        rag_service: KnowledgeSearch,
        checkpointer: AsyncSqliteSaver,
        max_steps: int = 5,
        cost_budget_usd: float = 0.02,
    ) -> None:
        self._llm_service = llm_service
        self._max_steps = max_steps
        self._cost_budget_usd = cost_budget_usd
        self._agent_tools = AgentService(
            llm_service=llm_service,
            rag_service=rag_service,
            max_steps=max_steps,
            cost_budget_usd=cost_budget_usd,
        )

        workflow = StateGraph(AgentState, context_schema=AgentContext)
        workflow.add_node("decide", self._decide)
        workflow.add_node("execute_tool", self._execute_tool)
        workflow.add_node("finalize", self._finalize)
        workflow.add_edge(START, "decide")
        workflow.add_conditional_edges(
            "decide",
            self._after_decision,
            {"tool": "execute_tool", "finish": "finalize"},
        )
        workflow.add_conditional_edges(
            "execute_tool",
            self._after_tool,
            {
                "continue": "decide",
                "retry": "decide",
                "finish": "finalize",
            },
        )
        workflow.add_edge("finalize", END)
        self._graph = workflow.compile(checkpointer=checkpointer)

    async def stream(
        self,
        question: str | None,
        records: Sequence[CorpusRecord],
        run_id: str,
        resume: bool = False,
    ) -> AsyncIterator[AgentStreamEvent]:
        config: RunnableConfig = {"configurable": {"thread_id": run_id}}
        if resume:
            checkpoint = await self._graph.aget_state(config)
            if not checkpoint.values or not checkpoint.next:
                raise ValueError("No resumable agent checkpoint exists for this run.")
            initial_state = None
            latest_state = dict(checkpoint.values)
        else:
            if question is None:
                raise ValueError("A new agent run requires a question.")
            initial_state = AgentState(
                question=question,
                step_count=0,
                retry_count=0,
                max_steps=self._max_steps,
                cost_usd=0.0,
                cost_budget_usd=self._cost_budget_usd,
                seen_tool_calls=[],
                citations=[],
                trace=[],
            )
            latest_state = dict(initial_state)

        async for update in self._graph.astream(
            initial_state,
            config,
            context=AgentContext(records=records),
            stream_mode="updates",
        ):
            if not isinstance(update, dict):
                continue
            for node_name, node_update in update.items():
                if not isinstance(node_update, dict):
                    continue
                trace_updates = node_update.get("trace", [])
                if isinstance(trace_updates, list):
                    if node_name == "execute_tool" and trace_updates:
                        checkpoint_values = dict(latest_state)
                        checkpoint_values.update(
                            {
                                key: value
                                for key, value in node_update.items()
                                if key != "trace"
                            }
                        )
                        checkpoint_values["trace"] = trace_updates
                        await self._graph.aupdate_state(
                            config,
                            checkpoint_values,
                            as_node=node_name,
                        )
                    for raw_step in trace_updates:
                        step = AgentTraceStep.model_validate(raw_step)
                        self._agent_tools.log_step(run_id, step)
                        yield AgentStreamEvent(
                            kind="step",
                            run_id=run_id,
                            step=step,
                        )

                for key, value in node_update.items():
                    if key == "trace" and isinstance(value, list):
                        latest_state[key] = [
                            *latest_state.get("trace", []),
                            *value,
                        ]
                    else:
                        latest_state[key] = value

                if node_name == "finalize":
                    answer = node_update.get("answer", NO_ANSWER)
                    step_count = node_update.get("step_count", 0)
                    cost_usd = node_update.get("cost_usd", 0.0)
                    stop_reason = node_update.get("stop_reason")
                    if not isinstance(stop_reason, str):
                        raise RuntimeError(
                            "Final agent state is missing its stop reason."
                        )
                    citations = [
                        Citation.model_validate(item)
                        for item in node_update.get("citations", [])
                    ]
                    self._agent_tools.log_run_finished(
                        run_id,
                        step_count,
                        cost_usd,
                        stop_reason,
                    )
                    yield AgentStreamEvent(
                        kind="token",
                        run_id=run_id,
                        text=answer,
                    )
                    yield AgentStreamEvent(
                        kind="done",
                        run_id=run_id,
                        steps=step_count,
                        cost_usd=cost_usd,
                        stop_reason=stop_reason,
                        citations=citations,
                    )

    async def _decide(self, state: AgentState) -> dict[str, object]:
        step_count = state["step_count"]
        remaining_budget = state["cost_budget_usd"] - state["cost_usd"]
        if remaining_budget <= 0:
            return {
                "action": "guard",
                "answer": NO_ANSWER,
                "stop_reason": "cost_budget",
            }

        trace = [AgentTraceStep.model_validate(item) for item in state.get("trace", [])]
        try:
            decision, usage = await self._llm_service.generate_structured(
                prompt=self._agent_tools.build_prompt(state["question"], trace),
                schema=AgentDecision,
                max_tokens=300,
                max_retries=1,
                request_cost_limit_usd=remaining_budget,
            )
        except BudgetExceededError as exc:
            return {
                "action": "guard",
                "answer": NO_ANSWER,
                "stop_reason": "cost_budget",
                "cost_usd": state["cost_usd"] + (exc.cost_usd or remaining_budget),
                "step_count": step_count + 1,
            }

        return {
            "action": decision.action,
            "tool_input": decision.tool_input,
            "answer": decision.answer,
            "step_count": step_count + 1,
            "cost_usd": state["cost_usd"] + usage.cost_usd,
        }

    async def _execute_tool(
        self,
        state: AgentState,
        runtime: Runtime[AgentContext],
    ) -> dict[str, object]:
        action = state["action"]
        if action not in {"knowledge_search", "ticket_lookup", "calculator"}:
            raise RuntimeError("Graph entered a tool node without a tool action.")

        tool_input = state["tool_input"]
        call_key = f"{action}:{tool_input.strip().casefold()}"
        seen_calls = list(state.get("seen_tool_calls", []))
        citation_map = {
            citation.document_id: citation
            for citation in (
                Citation.model_validate(item) for item in state.get("citations", [])
            )
        }

        if call_key in seen_calls:
            observation = (
                "This exact tool request already ran. Choose a different action."
            )
            new_citations: list[Citation] = []
        else:
            seen_calls.append(call_key)
            if runtime.context is None:
                raise RuntimeError("Agent graph is missing its document context.")
            observation, new_citations = await self._agent_tools.run_tool(
                action,
                tool_input,
                runtime.context["records"],
                citation_map,
            )

        failed = observation.startswith(
            (
                "Calculator error:",
                "Knowledge search unavailable:",
                "No ticket matched",
                "This exact tool request already ran.",
            )
        )
        retry_count = state.get("retry_count", 0) + 1 if failed else 0
        will_retry = (
            failed
            and retry_count <= MAX_TOOL_RETRIES
            and state["step_count"] < state["max_steps"]
        )
        trace_step = AgentTraceStep(
            step=state["step_count"],
            action=action,
            summary=(
                "Tool step failed; the graph will retry."
                if will_retry
                else "Tool step failed; the run is stopping."
                if failed
                else self._agent_tools.summary(action)
            ),
            tool_input=tool_input,
            observation=observation[:MAX_OBSERVATION_LENGTH],
            citations=new_citations,
        )
        update: dict[str, object] = {
            "observation": observation,
            "tool_error": failed,
            "retry_count": retry_count,
            "seen_tool_calls": seen_calls,
            "citations": [
                citation.model_dump(mode="json") for citation in citation_map.values()
            ],
            "trace": [trace_step.model_dump(mode="json")],
        }
        if failed and retry_count > MAX_TOOL_RETRIES:
            update["stop_reason"] = "tool_retry_limit"
            update["answer"] = NO_ANSWER
        elif state["step_count"] >= state["max_steps"]:
            update["stop_reason"] = "step_limit"
            update["answer"] = NO_ANSWER
        return update

    @staticmethod
    def _after_decision(state: AgentState) -> Literal["tool", "finish"]:
        if state["action"] in {"final", "guard"}:
            return "finish"
        return "tool"

    @staticmethod
    def _after_tool(state: AgentState) -> Literal["continue", "retry", "finish"]:
        if state.get("stop_reason") or state["step_count"] >= state["max_steps"]:
            return "finish"
        if state.get("tool_error"):
            return "retry"
        return "continue"

    @staticmethod
    def _finalize(state: AgentState) -> dict[str, object]:
        reason = state.get("stop_reason", "final")
        action: TraceAction = "final" if state.get("action") == "final" else "guard"
        step_number = state["step_count"]
        if action == "guard":
            step_number += 1
        trace_step = AgentTraceStep(
            step=max(1, step_number),
            action=action,
            summary=(
                "Preparing the final response."
                if action == "final"
                else f"Run stopped: {reason.replace('_', ' ')}."
            ),
            observation=(
                "The graph completed its final-answer node."
                if action == "final"
                else "A graph guard terminated the run."
            ),
        )
        return {
            "trace": [trace_step.model_dump(mode="json")],
            "answer": state.get("answer", NO_ANSWER),
            "stop_reason": reason,
            "step_count": state["step_count"],
            "cost_usd": state["cost_usd"],
            "citations": state.get("citations", []),
        }
