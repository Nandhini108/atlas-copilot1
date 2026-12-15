import pytest

from atlas.models.errors import AtlasValidationError
from atlas.models.ticket import Ticket


def test_create_valid_ticket():
    ticket = Ticket(
        id="TKT-1001",
        title="VPN issue",
        description="Unable to connect",
    )

    assert ticket.id == "TKT-1001"
    assert ticket.title == "VPN issue"
    assert ticket.status == "open"
    assert ticket.priority == "medium"


def test_reject_empty_ticket_id():
    with pytest.raises(AtlasValidationError, match="Ticket ID cannot be empty"):
        Ticket("", "VPN issue", "Unable to connect")


def test_reject_empty_ticket_title():
    with pytest.raises(AtlasValidationError, match="Ticket title cannot be empty"):
        Ticket("TKT-1001", "", "Unable to connect")


def test_reject_empty_description():
    with pytest.raises(
        AtlasValidationError, match="Ticket description cannot be empty"
    ):
        Ticket("TKT-1001", "VPN issue", "")


@pytest.mark.parametrize(
    "status",
    ["pending", "resolved", "waiting", ""],
)
def test_reject_invalid_status(status):
    with pytest.raises(AtlasValidationError, match="Invalid ticket status"):
        Ticket(
            "TKT-1001",
            "VPN issue",
            "Unable to connect",
            status=status,
        )


@pytest.mark.parametrize(
    "priority",
    ["urgent", "normal", "unknown", ""],
)
def test_reject_invalid_priority(priority):
    with pytest.raises(AtlasValidationError, match="Invalid ticket priority"):
        Ticket(
            "TKT-1001",
            "VPN issue",
            "Unable to connect",
            priority=priority,
        )
