"""Lead API contract."""

import hmac

from fastapi import APIRouter, Header, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field

from backend.app.core.config import get_settings
from backend.app.core.rate_limit import limiter
from backend.app.schemas.lead import LeadCreate, LeadResult
from backend.app.services.lead import LeadService
from database.supabase.client import SupabaseClient

router = APIRouter(prefix="/leads", tags=["leads"])


class ConfirmedInquiryWebhook(BaseModel):
    status: str = Field(pattern="^confirmed$")
    external_id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=40)
    company: str | None = Field(default=None, max_length=160)
    requirements: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=128)


@router.post("", response_model=LeadResult)
@limiter.limit("10/minute")
def create_lead(
    request: Request,
    lead: LeadCreate,
) -> LeadResult:
    """Create a consented lead through the existing inquiry mechanism."""
    if not lead.consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Consent is required before collecting lead information",
        )
    try:
        client = SupabaseClient().create()
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Lead service is temporarily unavailable",
        ) from exc

    try:
        lead_id = LeadService(client=client).create(lead)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Lead service is temporarily unavailable",
        ) from exc
    return LeadResult(status="submitted", lead_id=lead_id)


@router.post("/inquiry-webhook", response_model=LeadResult)
@limiter.limit("30/minute")
def sync_confirmed_inquiry(
    request: Request,
    payload: ConfirmedInquiryWebhook,
    x_texitech_webhook_secret: str = Header(default=""),
) -> LeadResult:
    """Synchronize only a confirmed, authorized WordPress submission."""
    configured = get_settings().texitech_inquiry_webhook_secret
    if not configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authorized inquiry webhook is not configured",
        )
    if not hmac.compare_digest(x_texitech_webhook_secret, configured):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook credentials",
        )

    try:
        lead_id = LeadService(client=SupabaseClient().create()).create(
            LeadCreate(
                name=payload.name,
                email=payload.email,
                phone=payload.phone,
                company=payload.company,
                requirements=payload.requirements,
                consent=True,
                conversation_id=payload.conversation_id,
                external_id=payload.external_id,
                lead_stage="form_submitted_lead",
            )
        )
        if payload.conversation_id:
            try:
                from backend.app.api.routes.chat import conversation_engine

                conversation_engine.mark_form_submitted(payload.conversation_id)
            except ImportError:
                pass
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Lead service is temporarily unavailable",
        ) from exc
    return LeadResult(status="confirmed", lead_id=lead_id)

