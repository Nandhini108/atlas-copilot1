from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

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
