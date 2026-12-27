from typing import Literal

from pydantic import BaseModel, Field


class GroundedAnswer(BaseModel):
    answer: str = Field(min_length=1)
    citation_numbers: list[int] = Field(default_factory=list)
    no_answer: bool = False


class Citation(BaseModel):
    number: int
    document_id: str
    title: str
    source: Literal["markdown", "csv", "api"]
    excerpt: str
    score: float = Field(ge=0, le=1)


class AskResult(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    no_answer: bool


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    top_k: int = Field(default=4, ge=1, le=10)
    source: Literal["markdown", "csv", "api"] | None = None
    kind: Literal["document", "ticket"] | None = None
    metadata_filters: dict[str, str] = Field(default_factory=dict, max_length=8)


class AskCitationCandidate(BaseModel):
    number: int
    document_id: str
    title: str
    source: Literal["markdown", "csv", "api"]
    excerpt: str
    score: float
