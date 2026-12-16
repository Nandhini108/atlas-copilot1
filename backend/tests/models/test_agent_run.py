import pytest

from atlas.models.agent_run import AgentRun
from atlas.models.errors import AtlasValidationError


def test_create_valid_agent_run():
    run = AgentRun(
        id="RUN-1001",
        agent_name="TicketAnalysisAgent",
        status="completed",
        input_ticket_id="TKT-1001",
        result="VPN issue analysed",
    )

    assert run.id == "RUN-1001"
    assert run.agent_name == "TicketAnalysisAgent"
    assert run.status == "completed"
    assert run.input_ticket_id == "TKT-1001"
    assert run.result == "VPN issue analysed"


def test_agent_run_result_defaults_to_none():
    run = AgentRun(
        "RUN-1002",
        "TicketAnalysisAgent",
        "running",
        "TKT-1002",
    )

    assert run.result is None


@pytest.mark.parametrize(
    ("field", "expected_error"),
    [
        ("id", "Agent run ID cannot be empty"),
        ("agent_name", "Agent name cannot be empty"),
        ("input_ticket_id", "Input ticket ID cannot be empty"),
    ],
)
def test_reject_empty_agent_run_fields(field, expected_error):
    values = {
        "id": "RUN-1001",
        "agent_name": "TicketAnalysisAgent",
        "status": "running",
        "input_ticket_id": "TKT-1001",
    }

    values[field] = ""

    with pytest.raises(AtlasValidationError, match=expected_error):
        AgentRun(**values)


@pytest.mark.parametrize(
    "status",
    ["waiting", "cancelled", "unknown", ""],
)
def test_reject_invalid_agent_run_status(status):
    with pytest.raises(AtlasValidationError, match="Invalid agent run status"):
        AgentRun(
            "RUN-1001",
            "TicketAnalysisAgent",
            status,
            "TKT-1001",
        )
