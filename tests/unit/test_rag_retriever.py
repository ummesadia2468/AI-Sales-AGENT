from datetime import UTC, datetime, timedelta

import pytest

from ai_services.rag.retriever import RagRetriever


@pytest.mark.unit
def test_sources_are_separate_and_metadata_is_attributed(tmp_path) -> None:
    retriever = RagRetriever(persist_directory=tmp_path)
    retriever.index_texitech_document(
        source_url="https://www.texitech.com/services/cloud/",
        title="Cloud services",
        content="Texitech provides cloud migration and managed Azure services.",
        document_type="service",
        retrieved_at=datetime.now(UTC),
    )
    retriever.index_document(
        source_url="https://www.t-shop.com.pk/product/laptop/",
        knowledge_source="tshop",
        title="Business laptop",
        content="A Lenovo laptop with 16GB RAM and a 512GB SSD.",
        document_type="product",
        retrieved_at=datetime.now(UTC),
    )

    texitech = retriever.retrieve(
        "What Azure cloud services are available?",
        knowledge_source="texitech",
    )
    tshop = retriever.retrieve(
        "Which laptop has 16GB RAM?",
        knowledge_source="tshop",
    )

    assert texitech
    assert texitech[0].knowledge_source == "texitech"
    assert texitech[0].source_url == "https://www.texitech.com/services/cloud/"
    assert tshop
    assert tshop[0].knowledge_source == "tshop"
    assert all(
        chunk.knowledge_source == "tshop"
        for chunk in tshop
    )


@pytest.mark.unit
def test_refresh_prevents_duplicates_and_stale_results_are_excluded(
    tmp_path,
) -> None:
    retriever = RagRetriever(persist_directory=tmp_path)
    old_url = "https://www.texitech.com/services/old/"

    retriever.index_texitech_document(
        source_url=old_url,
        content="Legacy Texitech identity services.",
        retrieved_at=datetime.now(UTC),
    )
    collection = retriever._collection("texitech")
    before = collection.count()

    retriever.index_texitech_document(
        source_url=old_url,
        content="Legacy Texitech identity services.",
        retrieved_at=datetime.now(UTC),
    )
    assert collection.count() == before

    retriever.index_texitech_document(
        source_url=old_url,
        content="Updated Texitech identity services.",
        retrieved_at=datetime.now(UTC) - timedelta(hours=25),
    )
    stale_results = retriever.retrieve(
        "Updated identity",
        knowledge_source="texitech",
    )
    assert stale_results == []
    assert retriever.is_stale(datetime.now(UTC) - timedelta(hours=25))
