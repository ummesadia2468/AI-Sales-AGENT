from datetime import UTC, datetime

import pytest

from ai_services.ollama.models import (
    OllamaInferenceResult,
    OllamaUsageMetrics,
)
from ai_services.sales_engine.engine import (
    LeadStage,
    SalesConversationEngine,
)
from catalogue.models import Product
from catalogue.repository import InMemoryProductRepository
from catalogue.service import ProductCatalogueService


class StubInferenceService:
    def generate(self, messages):  # type: ignore[no-untyped-def]
        joined = "\n".join(message.content for message in messages)
        if "UNAVAILABLE" in joined:
            reply = "I could not verify that information. "
        else:
            reply = "I understand the requirement and can help narrow the options."
        if "purchase intent" in joined.casefold():
            reply += " Would you like me to share the Texitech inquiry form?"
        return OllamaInferenceResult(
            reply=reply,
            model="test-model",
            metrics=OllamaUsageMetrics(response_time_ms=1.0),
        )


class StubRagRetriever:
    def retrieve(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        return []


def _engine() -> SalesConversationEngine:
    products = [
        Product(
            external_id="14515",
            name="Lenovo ThinkBook 14",
            source_url="https://www.t-shop.com.pk/product/14515/",
            retrieved_at=datetime.now(UTC),
            content_hash="hash-14515",
            brand="Lenovo",
            category="Notebooks",
            specifications={"Memory": "16GB RAM", "Storage": "512GB SSD"},
            published_price="222000",
            currency="PKR",
            availability="InStock",
        )
    ]
    return SalesConversationEngine(
        inference_service=StubInferenceService(),  # type: ignore[arg-type]
        rag_retriever=StubRagRetriever(),  # type: ignore[arg-type]
        catalogue_service=ProductCatalogueService(
            repository=InMemoryProductRepository(products)
        ),
    )


@pytest.mark.unit
def test_laptop_inquiry_qualifies_intended_use() -> None:
    engine = _engine()
    _, result, sources, qualification = engine.respond_with_sources(
        "I need a laptop for a small office",
        "laptop-test",
    )

    assert result.reply
    assert qualification.stage == LeadStage.QUALIFIED_LEAD
    assert qualification.intended_use == "office or business use"
    assert sources


@pytest.mark.unit
def test_business_it_and_document_management_are_distinguished() -> None:
    engine = _engine()
    _, _, _, it_qualification = engine.respond_with_sources(
        "We need business IT solutions for our head office",
        "it-test",
    )
    _, _, _, document_qualification = engine.respond_with_sources(
        "Can Texitech help with document management?",
        "document-test",
    )

    assert it_qualification.intended_use == "business IT solutions"
    assert document_qualification.intended_use == "document management"


@pytest.mark.unit
def test_bulk_order_collects_quantity_without_pressure() -> None:
    engine = _engine()
    _, _, _, qualification = engine.respond_with_sources(
        "I want to buy 25 laptops for next month",
        "bulk-test",
    )

    assert qualification.quantity == 25
    assert qualification.timeline == "next month"
    assert qualification.stage == LeadStage.QUALIFIED_LEAD


@pytest.mark.unit
def test_price_question_uses_structured_catalogue_record() -> None:
    engine = _engine()
    _, _, sources, _ = engine.respond_with_sources(
        "What is the price of the Lenovo ThinkBook 14?",
        "price-test",
    )

    assert "https://www.t-shop.com.pk/product/14515/" in sources


@pytest.mark.unit
def test_unavailable_product_returns_explicit_unavailable_context() -> None:
    engine = _engine()
    _, result, _, qualification = engine.respond_with_sources(
        "I want to buy a verified product named DragonBook X9",
        "unavailable-test",
    )

    assert result.reply.startswith("I could not verify")
    assert qualification.purchase_intent


@pytest.mark.unit
def test_visitor_does_not_become_lead() -> None:
    engine = _engine()
    _, _, _, qualification = engine.respond_with_sources(
        "Hello, please tell me about Texitech.",
        "visitor-test",
    )

    assert qualification.stage == LeadStage.VISITOR
    assert not qualification.purchase_intent


@pytest.mark.unit
def test_chat_recommendation_card_contains_verified_catalogue_fields() -> None:
    engine = _engine()
    engine.respond_with_sources(
        "I need a laptop for a small office",
        "card-test",
    )

    cards = engine.recommendation_cards(
        "I need a laptop for a small office",
        conversation_id="card-test",
    )

    assert cards
    card = cards[0]
    assert card["name"] == "Lenovo ThinkBook 14"
    assert card["source_url"] == "https://www.t-shop.com.pk/product/14515/"
    assert card["verified_price"] == "222000"
    assert card["currency"] == "PKR"
    assert card["availability"] == "InStock"
    assert card["specifications"]["Memory"] == "16GB RAM"
