"""Sales conversation orchestration."""

import re
from collections import OrderedDict
from dataclasses import dataclass
from enum import StrEnum
from uuid import uuid4

from ai_services.gemini.service import GeminiInferenceService
from ai_services.ollama.models import (
    OllamaChatMessage,
    OllamaInferenceResult,
)
from ai_services.ollama.service import OllamaInferenceService
from ai_services.rag.retriever import RagRetriever
from ai_services.sales_engine.context import ConversationContextStore
from ai_services.sales_engine.prompts import SALES_REPRESENTATIVE_SYSTEM_PROMPT
from catalogue.models import Product
from catalogue.service import ProductCatalogueService


class LeadStage(StrEnum):
    VISITOR = "visitor"
    INTERESTED_CUSTOMER = "interested_customer"
    QUALIFIED_LEAD = "qualified_lead"
    FORM_SUBMITTED_LEAD = "form_submitted_lead"


@dataclass
class LeadQualification:
    stage: LeadStage = LeadStage.VISITOR
    intended_use: str | None = None
    quantity: int | None = None
    budget: str | None = None
    timeline: str | None = None
    purchase_intent: bool = False
    contact_permission_requested: bool = False
    contact_permission_granted: bool = False

    def merge(self, message: str) -> "LeadQualification":
        lower = message.casefold()

        use_patterns = (
            ("document management", "document management"),
            ("document", "document management"),
            ("business it", "business IT solutions"),
            ("office", "office or business use"),
            ("gaming", "gaming"),
            ("student", "study or student use"),
            ("design", "design or graphics work"),
            ("development", "software development"),
            ("laptop", "laptop selection"),
        )
        for needle, use in use_patterns:
            if needle in lower and not self.intended_use:
                self.intended_use = use
                break

        quantity_match = re.search(
            r"\b(?:only\s+)?(\d{1,5})\s*(?:laptops?|pcs?|units?|machines?|desktops?)\b",
            lower,
        )
        if quantity_match:
            self.quantity = int(quantity_match.group(1))

        budget_match = re.search(
            r"\b(?:pkr|rs\.?|rupees?)\s*([\d,]+(?:\s*(?:to|-)\s*[\d,]+)?)",
            lower,
        )
        if budget_match:
            self.budget = f"PKR {budget_match.group(1).replace(',', '')}"

        if re.search(r"\b(today|tomorrow|this week|this month|next month|"
                     r"next quarter|\d+\s*(?:day|week|month)s?)\b", lower):
            match = re.search(
                r"(today|tomorrow|this week|this month|next month|"
                r"next quarter|\d+\s*(?:day|week|month)s?)",
                lower,
            )
            if match:
                self.timeline = match.group(1)

        interest_words = (
            "interested",
            "want",
            "need",
            "looking for",
            "buy",
            "purchase",
            "quote",
            "pricing",
            "price",
            "bulk",
        )
        self.purchase_intent = self.purchase_intent or any(
            word in lower for word in interest_words
        )

        if re.search(r"\b(yes|sure|okay|ok|please)\b", lower):
            if self.contact_permission_requested:
                self.contact_permission_granted = True

        if any(word in lower for word in ("no thanks", "not now", "don't contact")):
            self.contact_permission_granted = False

        if self.purchase_intent and self.stage == LeadStage.VISITOR:
            self.stage = LeadStage.INTERESTED_CUSTOMER
        if (
            self.purchase_intent
            and (
                self.quantity is not None
                or self.budget is not None
                or self.timeline is not None
                or self.intended_use is not None
            )
        ):
            self.stage = LeadStage.QUALIFIED_LEAD
        return self


@dataclass
class SalesConversationEngine:
    inference_service: OllamaInferenceService | GeminiInferenceService | None = None
    context_store: ConversationContextStore | None = None
    rag_retriever: RagRetriever | None = None
    catalogue_service: ProductCatalogueService | None = None
    qualifications: dict[str, LeadQualification] | None = None
    recommendation_cache: dict[str, list[Product]] | None = None

    def _qualifications(self) -> dict[str, LeadQualification]:
        if self.qualifications is None:
            self.qualifications = OrderedDict()
        return self.qualifications

    def qualify_message(
        self,
        message: str,
        conversation_id: str,
    ) -> LeadQualification:
        qualification = self._qualifications().get(conversation_id)
        if qualification is None:
            qualification = LeadQualification()
            self._qualifications()[conversation_id] = qualification
        if isinstance(self.qualifications, OrderedDict):
            self.qualifications.move_to_end(conversation_id)
            while len(self.qualifications) > 500:
                self.qualifications.popitem(last=False)
        return qualification.merge(message)

    def mark_form_submitted(self, conversation_id: str) -> LeadQualification:
        qualification = self._qualifications().setdefault(
            conversation_id,
            LeadQualification(),
        )
        qualification.stage = LeadStage.FORM_SUBMITTED_LEAD
        return qualification

    def _service(
        self,
    ) -> OllamaInferenceService | GeminiInferenceService:
        if self.inference_service is None:
            self.inference_service = OllamaInferenceService()
        return self.inference_service

    def _contexts(self) -> ConversationContextStore:
        if self.context_store is None:
            self.context_store = ConversationContextStore()
        return self.context_store

    def _rag(self) -> RagRetriever:
        if self.rag_retriever is None:
            self.rag_retriever = RagRetriever()
        return self.rag_retriever

    def _catalogue(self) -> ProductCatalogueService:
        if self.catalogue_service is None:
            self.catalogue_service = ProductCatalogueService()
        return self.catalogue_service

    def _recommendation_cache(self) -> dict[str, list[Product]]:
        if self.recommendation_cache is None:
            self.recommendation_cache = OrderedDict()
        return self.recommendation_cache

    def _search_catalogue(self, message: str, limit: int = 3) -> list[Product]:
        lower = message.casefold()
        category: str | None = None
        category_aliases = (
            ("headphone", "Headphones & Headsets"),
            ("headset", "Headphones & Headsets"),
            ("keyboard", "Keyboards"),
            ("mouse", "Mice"),
            ("laptop", "Notebooks"),
            ("notebook", "Notebooks"),
            ("scanner", "Office Scanners"),
            ("printer", "Scanners & Printers"),
        )
        for needle, category_name in category_aliases:
            if needle in lower:
                category = category_name
                break
        return self._catalogue().search(
            message,
            category=category,
            limit=limit,
        )

    def recommendation_cards(
        self,
        message: str,
        limit: int = 3,
        conversation_id: str | None = None,
        products: list[Product] | None = None,
    ) -> list[dict[str, object]]:
        cards: list[dict[str, object]] = []
        try:
            if products is None:
                if conversation_id:
                    products = self._recommendation_cache().get(
                        conversation_id
                    )
                if products is None:
                    products = self._catalogue().search(message, limit=limit)
        except Exception:
            products = []
        for product in products:
            stale = self._catalogue().is_stale(product)
            price = product.discounted_price or product.published_price
            cards.append(
                {
                    "external_id": product.external_id,
                    "name": product.name,
                    "source_url": product.source_url,
                    "image_url": product.image_urls[0]
                    if product.image_urls
                    else None,
                    "verified_price": str(price)
                    if price is not None and not stale
                    else None,
                    "discounted_price": str(product.discounted_price)
                    if product.discounted_price is not None and not stale
                    else None,
                    "currency": product.currency if not stale else None,
                    "availability": product.availability
                    if not stale
                    else None,
                    "category": product.category,
                    "specifications": (
                        product.specifications if not stale else {}
                    ),
                    "stale": stale,
                }
            )
        return cards

    def respond_with_sources(
        self,
        message: str,
        conversation_id: str | None = None,
    ) -> tuple[str, OllamaInferenceResult, list[str], LeadQualification]:
        active_id = conversation_id or str(uuid4())
        contexts = self._contexts()
        qualification = self.qualify_message(message, active_id)

        company_chunks = self._rag().retrieve(
            message,
            limit=3,
            knowledge_source="texitech",
        )
        try:
            products = self._search_catalogue(message, limit=3)
        except Exception as exc:
            import logging

            logging.getLogger(__name__).warning(
                "TShop catalogue repository unavailable",
                extra={"error": str(exc)},
            )
            products = []
        verified_context: list[str] = []
        sources: list[str] = []

        for chunk in company_chunks:
            freshness = "stale" if chunk.stale else "fresh"
            verified_context.append(
                "[Texitech company source]\n"
                f"Source URL: {chunk.source_url}\n"
                f"Retrieval status: {freshness}\n"
                f"{chunk.text}"
            )
            if chunk.source_url:
                sources.append(chunk.source_url)

        if re.search(r"\bcompare\b|\bversus\b|\bvs\b", message.casefold()):
            fresh_ids = [
                product.external_id
                for product in products
                if not self._catalogue().is_stale(product)
            ]
            if len(fresh_ids) >= 2:
                comparison = self._catalogue().compare(fresh_ids)
                comparison_lines = [
                    "Verified TShop comparison (missing values are unavailable):"
                ]
                for field in comparison.fields:
                    values = ", ".join(
                        f"{product_id}={value or 'unavailable'}"
                        for product_id, value in field.values.items()
                    )
                    comparison_lines.append(f"- {field.name}: {values}")
                verified_context.append("\n".join(comparison_lines))
            else:
                verified_context.append(
                    "Comparison instruction: no two fresh TShop records were "
                    "verified. Do not compare missing or stale fields."
                )

        objection = re.search(
            r"\btoo (?:expensive|costly|high)\b|"
            r"\bcan't afford\b|\bbudget\b|"
            r"\bnot sure\b|\bneed to think\b",
            message.casefold(),
        )
        if objection:
            verified_context.append(
                "Objection handling instruction: acknowledge the concern calmly, "
                "ask whether a budget or priority is available, and offer options "
                "only from verified records."
            )

        for product in products:
            if self._catalogue().is_stale(product):
                verified_context.append(
                    "[TShop structured product record]\n"
                    f"Product: {product.name}\n"
                    f"Source URL: {product.source_url}\n"
                    "Status: stale; price and availability are unavailable "
                    "until refreshed from TShop."
                )
            else:
                price = (
                    f"{product.currency} {product.discounted_price}"
                    if product.discounted_price is not None
                    else (
                        f"{product.currency} {product.published_price}"
                        if product.published_price is not None
                        else "not provided"
                    )
                )
                verified_context.append(
                    "[TShop structured product record]\n"
                    f"Product: {product.name}\n"
                    f"Published price: {product.published_price}\n"
                    f"Discounted price: {product.discounted_price}\n"
                    f"Currency: {product.currency}\n"
                    f"Availability: {product.availability or 'not provided'}\n"
                    f"Specifications: {product.specifications}\n"
                    f"Source URL: {product.source_url}\n"
                    "Status: fresh structured TShop record."
                )
                if price != "not provided":
                    verified_context[-1] += f"\nAuthoritative displayed price: {price}"
            if product.source_url:
                sources.append(product.source_url)

        lower_message = message.casefold()
        greeting = re.search(
            r"\b(hi|hello|hey|good morning|good afternoon|good evening)\b",
            lower_message,
        )
        if not verified_context and not greeting:
            verified_context.append(
                "UNAVAILABLE: No verified Texitech company or TShop product "
                "information was found for this request."
            )

        missing_fields: list[str] = []
        if qualification.purchase_intent:
            if qualification.intended_use is None:
                missing_fields.append("the intended use")
            if qualification.quantity is None:
                missing_fields.append("the quantity")
            if qualification.budget is None:
                missing_fields.append("the available budget")
            if qualification.timeline is None:
                missing_fields.append("the purchase timeline")

        qualification_prompt = (
            "Professional sales qualification context:\n"
            f"- Lead stage: {qualification.stage.value}\n"
            f"- Purchase intent: {qualification.purchase_intent}\n"
            f"- Intended use: {qualification.intended_use or 'not yet known'}\n"
            f"- Quantity: {qualification.quantity or 'not yet known'}\n"
            f"- Budget: {qualification.budget or 'not yet known'}\n"
            f"- Timeline: {qualification.timeline or 'not yet known'}\n"
            "Ask at most one useful follow-up question. Do not repeat "
            "information already supplied. Never pressure the visitor. "
        )
        if missing_fields:
            qualification_prompt += (
                "When information is needed and the conversation is suitable, "
                "ask about one of these missing items: "
                + ", ".join(missing_fields[:2])
                + ". "
            )
        if qualification.purchase_intent:
            qualification_prompt += (
                "If interest is genuine, offer the existing Texitech inquiry "
                "form at https://www.texitech.com/ai-sale-agent/. "
                "Ask permission before requesting contact details."
            )

        history = contexts.get(active_id)
        grounded_prompt = (
            "Use only the following verified source context. "
            "Texitech context may answer company and service questions. "
            "TShop price and availability facts must come only from its "
            "structured product records, never from a vector embedding. "
            "If the required fact is absent or stale, state that it is "
            "unavailable and do not guess.\n\n"
            + "\n\n".join(verified_context)
        )
        messages = [
            OllamaChatMessage(
                role="system",
                content=SALES_REPRESENTATIVE_SYSTEM_PROMPT,
            ),
            OllamaChatMessage(role="system", content=grounded_prompt),
            OllamaChatMessage(role="system", content=qualification_prompt),
            *history,
            OllamaChatMessage(role="user", content=message),
        ]

        result = self._service().generate(messages)
        contexts.append(
            active_id,
            OllamaChatMessage(role="user", content=message),
        )
        contexts.append(
            active_id,
            OllamaChatMessage(role="assistant", content=result.reply),
        )
        cache = self._recommendation_cache()
        cache[active_id] = products
        if isinstance(cache, OrderedDict):
            cache.move_to_end(active_id)
            while len(cache) > 500:
                cache.popitem(last=False)
        return (
            active_id,
            result,
            list(dict.fromkeys(sources)),
            qualification,
        )

    def respond(
        self,
        message: str,
        conversation_id: str | None = None,
    ) -> tuple[str, OllamaInferenceResult]:
        active_id, result, _, _ = self.respond_with_sources(
            message,
            conversation_id,
        )
        return active_id, result

