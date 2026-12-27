import pytest

from atlas.ingest.schema import CorpusRecord
from atlas.rag.chunking import chunk_record


def test_chunk_record_preserves_overlap_and_source_metadata() -> None:
    record = CorpusRecord(
        id="kb:vpn#1",
        source="markdown",
        kind="document",
        title="VPN guide",
        text="alpha beta gamma delta epsilon zeta eta theta",
        metadata={"owner": "IT"},
    )

    chunks = chunk_record(record, chunk_size=24, overlap=6)

    assert len(chunks) > 1
    assert chunks[0].text.startswith("VPN guide\n")
    assert chunks[0].metadata["document_id"] == "kb:vpn#1"
    assert chunks[0].metadata["meta_owner"] == "IT"
    assert chunks[0].text.splitlines()[-1].split()[-1] in chunks[1].text


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(0, 0), (10, 10), (10, -1)],
)
def test_chunk_record_rejects_invalid_chunk_settings(
    chunk_size: int,
    overlap: int,
) -> None:
    record = CorpusRecord(
        id="doc:1",
        source="markdown",
        kind="document",
        title="Guide",
        text="Some document text.",
    )

    with pytest.raises(ValueError):
        chunk_record(record, chunk_size, overlap)
