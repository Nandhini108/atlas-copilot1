from dataclasses import dataclass

from atlas.models.errors import AtlasValidationError


@dataclass
class Document:
    id: str
    title: str
    content: str
    source: str

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise AtlasValidationError("Document ID cannot be empty")

        if not self.title.strip():
            raise AtlasValidationError("Document title cannot be empty")

        if not self.content.strip():
            raise AtlasValidationError("Document content cannot be empty")

        if not self.source.strip():
            raise AtlasValidationError("Document source cannot be empty")
