from dataclasses import dataclass

from atlas.models.errors import AtlasValidationError


@dataclass
class AgentRun:
    id: str
    agent_name: str
    status: str
    input_ticket_id: str
    result: str | None = None

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise AtlasValidationError("Agent run ID cannot be empty")

        if not self.agent_name.strip():
            raise AtlasValidationError("Agent name cannot be empty")

        if self.status not in {"pending", "running", "completed", "failed"}:
            raise AtlasValidationError("Invalid agent run status")

        if not self.input_ticket_id.strip():
            raise AtlasValidationError("Input ticket ID cannot be empty")
