import pytest

from atlas.models.answer import Answer
from atlas.models.errors import AtlasValidationError


def test_create_valid_answer():
    answer = Answer(
        ticket_id="TKT-1001",
        content="Restart the VPN client",
        source_document_ids=["DOC-1001"],
    )

    assert answer.ticket_id == "TKT-1001"
    assert answer.content == "Restart the VPN client"
    assert answer.source_document_ids == ["DOC-1001"]


def test_answer_has_empty_source_list_by_default():
    answer = Answer("TKT-1001", "Restart VPN")

    assert answer.source_document_ids == []


@pytest.mark.parametrize(
    ("ticket_id", "content", "expected_error"),
    [
        ("", "Restart VPN", "Answer ticket ID cannot be empty"),
        ("TKT-1001", "", "Answer content cannot be empty"),
    ],
)
def test_reject_invalid_answer_fields(ticket_id, content, expected_error):
    with pytest.raises(AtlasValidationError, match=expected_error):
        Answer(ticket_id, content)


def test_reject_empty_source_document_id():
    with pytest.raises(
        AtlasValidationError,
        match="Source document IDs cannot be empty",
    ):
        Answer("TKT-1001", "Restart VPN", [""])


def test_answers_have_independent_source_lists():
    first = Answer("TKT-1001", "Restart VPN")
    second = Answer("TKT-1002", "Check network")

    first.source_document_ids.append("DOC-1001")

    assert first.source_document_ids == ["DOC-1001"]
    assert second.source_document_ids == []
