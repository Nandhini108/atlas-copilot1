from atlas.api.deps import DocumentStore, Settings, load_initial_documents
from atlas.ingest.schema import CorpusRecord


def test_document_store_add_get_and_list():
    store = DocumentStore()

    record = CorpusRecord(
        id="kb:test#1",
        source="markdown",
        kind="document",
        title="Test document",
        text="Test content",
    )

    store.add(record)

    assert store.get("kb:test#1") == record

    items, total = store.list()

    assert total == 1
    assert items == [record]


def test_document_store_filters_by_source():
    store = DocumentStore()

    store.add(
        CorpusRecord(
            id="kb:test#1",
            source="markdown",
            kind="document",
            title="Markdown document",
            text="Content",
        )
    )

    items, total = store.list(source="csv")

    assert total == 0
    assert items == []


def test_document_store_pagination():
    store = DocumentStore()

    for index in range(3):
        store.add(
            CorpusRecord(
                id=f"kb:test#{index}",
                source="markdown",
                kind="document",
                title=f"Document {index}",
                text="Content",
            )
        )

    items, total = store.list(limit=1, offset=1)

    assert total == 3
    assert len(items) == 1
    assert items[0].id == "kb:test#1"


def test_load_initial_documents():
    settings = Settings(raw_data_dir="data/raw")

    store = load_initial_documents(settings)

    items, total = store.list()

    assert total > 0
    assert items
