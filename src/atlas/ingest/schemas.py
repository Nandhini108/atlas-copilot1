from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)


class TicketInput(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="ignore",
    )

    id: int
    title: str = Field(min_length=3, max_length=200)
    priority: Literal["low", "medium", "high", "urgent"]
    category: str
    created_at: datetime | None = None
    closed_at: datetime | None = None
    customer_id: str
    tags: str

    @field_validator("priority", mode="before")
    @classmethod
    def normalise_priority(cls, value: str) -> str:
        normalized = value.strip().lower()

        aliases = {
            "med": "medium",
            "hi": "high",
        }

        return aliases.get(normalized, normalized)

    @field_validator("created_at", "closed_at", mode="before")
    @classmethod
    def parse_ticket_dates(cls, value):
        if value is None or value == "":
            return None

        if isinstance(value, datetime):
            return value

        value = str(value).strip()

        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            try:
                return datetime.strptime(
                    value,
                    "%Y/%m/%d %H:%M",
                )
            except ValueError as err:
                raise ValueError(f"Unsupported date format: {value}") from err


def validate_ticket_rows(
    rows: list[dict],
    source: str = "csv",
) -> tuple[list[TicketInput], list[dict]]:
    good = []
    bad = []

    for row in rows:
        try:
            ticket = TicketInput.model_validate(row)
            good.append(ticket)
        except ValidationError as error:
            bad.append(
                {
                    "row": row,
                    "errors": error.errors(),
                    "source": source,
                }
            )

    return good, bad
