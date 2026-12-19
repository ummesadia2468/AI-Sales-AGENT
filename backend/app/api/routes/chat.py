"""Public chat API."""

import hmac

from fastapi import APIRouter, HTTPException, Request, Response, status

from ai_services.gemini.service import (
    GeminiInferenceError,
    GeminiInferenceService,
)
from ai_services.ollama.errors import OllamaError
from ai_services.ollama.service import OllamaInferenceService
from ai_services.sales_engine.context import ConversationContextStore
from ai_services.sales_engine.engine import SalesConversationEngine
from backend.app.core.chat_session import (
    issue_chat_session_id,
    verify_chat_session_id,
)
from backend.app.core.config import get_settings
from backend.app.core.rate_limit import limiter
from backend.app.schemas.chat import ChatRequest, ChatResponse
from catalogue.repository import SupabaseProductRepository
from catalogue.service import ProductCatalogueService
from database.supabase.client import SupabaseClient

router = APIRouter(prefix="/chat", tags=["chat"])
try:
    _supabase_client = SupabaseClient().create()
except RuntimeError:
    _supabase_client = None
try:
    _catalogue_service = (
        ProductCatalogueService(
            repository=SupabaseProductRepository(
                SupabaseClient().create()
            )
        )
        if _supabase_client is not None
        else ProductCatalogueService()
    )
except RuntimeError:
    _catalogue_service = ProductCatalogueService()
conversation_engine = SalesConversationEngine(
    inference_service=(
        GeminiInferenceService()
        if get_settings().ai_primary_provider.casefold() == "gemini"
        else OllamaInferenceService()
    ),
    context_store=ConversationContextStore(supabase_client=_supabase_client),
    catalogue_service=_catalogue_service,
)

def _inquiry_form_url(conversation_id: str) -> str:
    settings = get_settings()
    base_url = (
        settings.texitech_inquiry_form_staging_url.strip()
        or settings.texitech_inquiry_form_url.strip()
        or "https://www.texitech.com/ai-sale-agent/"
    )
    separator = "&" if "?" in base_url else "?"
    return (
        f"{base_url}{separator}conversation_id="
        f"{conversation_id}&source=ai_sales_widget"
    )


@router.post("", response_model=ChatResponse)
@limiter.limit("30/minute")
def chat(
    request: Request,
    response: Response,
    payload: ChatRequest,
) -> ChatResponse:
    cookie_session = request.cookies.get("texitech_chat_session")
    supplied_session = payload.conversation_id

    if supplied_session and not verify_chat_session_id(supplied_session):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid conversation session",
        )
    if (
        supplied_session
        and cookie_session
        and not hmac.compare_digest(supplied_session, cookie_session)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Conversation session mismatch",
        )

    conversation_id = supplied_session or issue_chat_session_id()
    response.set_cookie(
        "texitech_chat_session",
        conversation_id,
        httponly=True,
        secure=get_settings().app_env == "production",
        samesite="lax",
        max_age=60 * 60 * 24,
    )
    try:
        conversation_id, result, sources, qualification = (
            conversation_engine.respond_with_sources(
                message=payload.message,
                conversation_id=conversation_id,
            )
        )
    except (OllamaError, GeminiInferenceError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI sales service is temporarily unavailable",
        ) from exc

    return ChatResponse(
        conversation_id=conversation_id,
        reply=result.reply,
        sources=sources,
        lead_stage=qualification.stage.value,
        purchase_intent=qualification.purchase_intent,
        intended_use=qualification.intended_use,
        quantity=qualification.quantity,
        budget=qualification.budget,
        timeline=qualification.timeline,
        offer_inquiry_form=qualification.purchase_intent,
        inquiry_form_url=_inquiry_form_url(conversation_id),
        inquiry_form_embed_supported=(
            get_settings().texitech_inquiry_form_embed_supported
        ),
        product_recommendations=(
            conversation_engine.recommendation_cards(
                payload.message,
                conversation_id=conversation_id,
            )
        ),
        model=result.model,
        metrics=result.metrics,
    )

