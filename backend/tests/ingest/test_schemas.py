from datetime import datetime

import pytest
from pydantic import ValidationError

from atlas.ingest.schemas import TicketInput, validate_ticket_rows

VALID_TICKET = {
    "id": "1001",
    "title": "VPN connection issue",
    "priority": "HIGH",
    "category": "software",
    "created_at": "2026-01-27",
    "closed_at": "2026-01-27 18:58:23",
    "customer_id": "C-057",
    "tags": "outlook",
}


def test_ticket_input_valid_data() -> None:
    ticket = TicketInput.model_validate(VALID_TICKET)

    assert ticket.id == 1001
    assert ticket.title == "VPN connection issue"
    assert ticket.priority == "high"
    assert ticket.category == "software"
    assert isinstance(ticket.created_at, datetime)
    assert isinstance(ticket.closed_at, datetime)
    assert ticket.customer_id == "C-057"
    assert ticket.tags == "outlook"


def test_ticket_input_normalizes_medium_priority() -> None:
    ticket = TicketInput.model_validate(
        {
            **VALID_TICKET,
            "priority": "med",
        }
    )

    assert ticket.priority == "medium"


def test_ticket_input_normalizes_high_priority_alias() -> None:
    ticket = TicketInput.model_validate(
        {
            **VALID_TICKET,
            "priority": "hi",
        }
    )

    assert ticket.priority == "high"


def test_ticket_input_accepts_urgent_priority() -> None:
    ticket = TicketInput.model_validate(
        {
            **VALID_TICKET,
            "priority": "urgent",
        }
    )

    assert ticket.priority == "urgent"


def test_ticket_input_rejects_invalid_priority() -> None:
    with pytest.raises(ValidationError):
        TicketInput.model_validate(
            {
                **VALID_TICKET,
                "priority": "critical",
            }
        )


def test_ticket_input_rejects_short_title() -> None:
    with pytest.raises(ValidationError):
        TicketInput.model_validate(
            {
                **VALID_TICKET,
                "title": "OK",
            }
        )


def test_ticket_input_ignores_extra_fields() -> None:
    ticket = TicketInput.model_validate(
        {
            **VALID_TICKET,
            "unexpected_field": "extra value",
        }
    )

    assert ticket.title == "VPN connection issue"


def test_ticket_input_accepts_missing_closed_at() -> None:
    ticket = TicketInput.model_validate(
        {
            **VALID_TICKET,
            "closed_at": "",
        }
    )

    assert ticket.closed_at is None


def test_validate_ticket_rows_accepts_valid_rows() -> None:
    rows = [
        VALID_TICKET,
        {
            **VALID_TICKET,
            "id": "1002",
            "title": "Email issue",
            "priority": "medium",
        },
    ]

    good, bad = validate_ticket_rows(rows)

    assert len(good) == 2
    assert len(bad) == 0


def test_validate_ticket_rows_rejects_invalid_rows() -> None:
    rows = [
        VALID_TICKET,
        {
            **VALID_TICKET,
            "id": "1002",
            "priority": "critical",
        },
        {
            **VALID_TICKET,
            "id": "1003",
            "title": "OK",
        },
    ]

    good, bad = validate_ticket_rows(rows)

    assert len(good) == 1
    assert len(bad) == 2


def test_validate_ticket_rows_preserves_rejection_details() -> None:
    rows = [
        {
            **VALID_TICKET,
            "id": "1002",
            "priority": "critical",
        },
    ]

    good, bad = validate_ticket_rows(rows)

    assert len(good) == 0
    assert len(bad) == 1
    assert bad[0]["row"]["id"] == "1002"
    assert bad[0]["errors"][0]["loc"] == ("priority",)
    assert bad[0]["source"] == "csv"
