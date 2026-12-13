from dataclasses import dataclass

from atlas.models.errors import AtlasValidationError


@dataclass
class Ticket:
    id: str
    title: str
    description: str
    status: str = "open"
    priority: str = "medium"

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise AtlasValidationError("Ticket ID cannot be empty")

        if not self.title.strip():
            raise AtlasValidationError("Ticket title cannot be empty")

        if not self.description.strip():
            raise AtlasValidationError("Ticket description cannot be empty")

        if self.status not in {"open", "in_progress", "closed"}:
            raise AtlasValidationError("Invalid ticket status")

        if self.priority not in {"low", "medium", "high", "critical"}:
            raise AtlasValidationError("Invalid ticket priority")
