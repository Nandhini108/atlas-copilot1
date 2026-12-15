from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from atlas.llm.schemas import TicketSummary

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
