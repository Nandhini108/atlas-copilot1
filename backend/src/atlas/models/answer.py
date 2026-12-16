from dataclasses import dataclass, field

from atlas.models.errors import AtlasValidationError


@dataclass
class Answer:
    ticket_id: str
    content: str
    source_document_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.ticket_id.strip():
            raise AtlasValidationError("Answer ticket ID cannot be empty")

        if not self.content.strip():
            raise AtlasValidationError("Answer content cannot be empty")

        if any(not document_id.strip() for document_id in self.source_document_ids):
            raise AtlasValidationError("Source document IDs cannot be empty")
