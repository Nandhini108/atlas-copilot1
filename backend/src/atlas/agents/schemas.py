from typing import Literal

from pydantic import BaseModel, Field, model_validator

from atlas.rag.schemas import Citation

AgentAction = Literal["knowledge_search", "ticket_lookup", "calculator", "final"]
TraceAction = Literal[
    "knowledge_search",
    "ticket_lookup",
    "calculator",
    "final",
    "guard",
]


class AgentDecision(BaseModel):
    action: AgentAction
    tool_input: str = Field(
        default="",
        max_length=4000,
        description="Search query, exact ticket ID, or arithmetic expression.",
    )
    answer: str = Field(
        default="",
        max_length=4000,
        description="Final user response. Only use when action is final.",
    )

    @model_validator(mode="after")
    def validate_action_output(self) -> "AgentDecision":
        if self.action == "final" and not self.answer.strip():
            raise ValueError("A final action requires a non-empty answer.")
        if self.action != "final" and not self.tool_input.strip():
            raise ValueError("A tool action requires a non-empty tool input.")
        return self


class AgentTraceStep(BaseModel):
    step: int = Field(ge=1)
    action: TraceAction
    summary: str = Field(max_length=240)
    tool_input: str = Field(default="", max_length=4000)
    observation: str = Field(max_length=2000)
    citations: list[Citation] = Field(default_factory=list)


class AgentStreamEvent(BaseModel):
    kind: Literal["step", "token", "done"]
    run_id: str
    step: AgentTraceStep | None = None
    text: str | None = None
    steps: int = 0
    cost_usd: float = 0.0
    stop_reason: str | None = None
    citations: list[Citation] = Field(default_factory=list)
