"""Chat request and response schemas."""

from pydantic import BaseModel, Field

from ai_services.ollama.models import OllamaUsageMetrics


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=512)


class ProductRecommendationCard(BaseModel):
    external_id: str
    name: str
    source_url: str
    image_url: str | None = None
    verified_price: str | None = None
    discounted_price: str | None = None
    currency: str | None = None
    availability: str | None = None
    category: str | None = None
    specifications: dict[str, str] = Field(default_factory=dict)
    stale: bool = False


class ChatResponse(BaseModel):
    conversation_id: str | None
    reply: str
    sources: list[str]
    lead_stage: str = "visitor"
    purchase_intent: bool = False
    intended_use: str | None = None
    quantity: int | None = None
    budget: str | None = None
    timeline: str | None = None
    offer_inquiry_form: bool = False
    inquiry_form_url: str = "https://www.texitech.com/ai-sale-agent/"
    inquiry_form_embed_supported: bool = True
    product_recommendations: list[ProductRecommendationCard] = Field(
        default_factory=list
    )
    model: str | None = None
    metrics: OllamaUsageMetrics | None = None

