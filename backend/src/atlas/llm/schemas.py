from typing import Literal

from pydantic import BaseModel, Field


class TicketSummary(BaseModel):
    severity: Literal["low", "medium", "high", "urgent"]

    category: str = Field(
        min_length=2,
        max_length=100,
    )

    entities: list[str] = Field(
        default_factory=list,
    )

    summary: str = Field(
        min_length=10,
        max_length=1000,
    )
