from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from atlas.llm.schemas import TicketSummary
from atlas.rag.schemas import Citation

SourceType = Literal["markdown", "csv", "api"]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str


class IngestRequest(BaseModel):
    sources: list[SourceType] = Field(min_length=1)


class IngestReport(BaseModel):
    rows: int = Field(ge=0)
    rejects: int = Field(ge=0)
    failures: list[str] = Field(default_factory=list)


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    text: str
    source: SourceType
    created_at: datetime | None = None


class Page[T](BaseModel):
    items: list[T]
    total: int = Field(ge=0)


class SummarizeRequest(BaseModel):
    ticket_text: str = Field(
        min_length=10,
        max_length=10000,
        description="Support ticket text to summarize",
    )


class SummarizeIn(BaseModel):
    document_id: str | None = Field(default=None, min_length=1)
    text: str | None = Field(
        default=None,
        min_length=10,
        max_length=10000,
    )

    @model_validator(mode="after")
    def validate_input(self) -> "SummarizeIn":
        if (self.document_id is None) == (self.text is None):
            raise ValueError("Provide exactly one of document_id or text.")
        return self


class TelemetryOut(BaseModel):
    request_id: str
    model: str
    prompt_version: str
    started_at: str
    outcome: str
    attempts: int
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: float
    error: str | None = None


class SummarizeOut(BaseModel):
    summary: TicketSummary
    telemetry: TelemetryOut


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    top_k: int = Field(default=4, ge=1, le=10)
    source: SourceType | None = None
    kind: Literal["document", "ticket"] | None = None
    metadata_filters: dict[str, str] = Field(default_factory=dict, max_length=8)

    @field_validator("metadata_filters")
    @classmethod
    def validate_metadata_filters(
        cls,
        filters: dict[str, str],
    ) -> dict[str, str]:
        for key, value in filters.items():
            if not key.isascii() or not key.isidentifier() or not value.strip():
                raise ValueError(
                    "Metadata filters must use identifier keys and non-empty values."
                )

        return filters


class AskStreamRequest(AskRequest):
    conversation_id: UUID


class AgentStreamRequest(BaseModel):
    question: str | None = Field(default=None, min_length=3, max_length=4000)
    run_id: UUID | None = None
    resume: bool = False

    @model_validator(mode="after")
    def validate_run_request(self) -> "AgentStreamRequest":
        if self.resume and self.run_id is None:
            raise ValueError("A run ID is required to resume an agent run.")
        if not self.resume and self.run_id is not None:
            raise ValueError("A run ID is only accepted when resuming.")
        if not self.resume and self.question is None:
            raise ValueError("A question is required for a new agent run.")
        return self


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    no_answer: bool
