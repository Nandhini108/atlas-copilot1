import pytest

from atlas.models.document import Document
from atlas.models.errors import AtlasValidationError


def test_create_valid_document():
    document = Document(
        id="DOC-1001",
        title="VPN Troubleshooting",
        content="Steps to reconnect to VPN",
        source="Knowledge Base",
    )

    assert document.id == "DOC-1001"
    assert document.title == "VPN Troubleshooting"
    assert document.content == "Steps to reconnect to VPN"
    assert document.source == "Knowledge Base"


@pytest.mark.parametrize(
    ("field", "expected_error"),
    [
        ("id", "Document ID cannot be empty"),
        ("title", "Document title cannot be empty"),
        ("content", "Document content cannot be empty"),
        ("source", "Document source cannot be empty"),
    ],
)
def test_reject_empty_document_fields(field, expected_error):
    values = {
        "id": "DOC-1001",
        "title": "VPN Troubleshooting",
        "content": "Steps to reconnect to VPN",
        "source": "Knowledge Base",
    }

    values[field] = ""

    with pytest.raises(AtlasValidationError, match=expected_error):
        Document(**values)
