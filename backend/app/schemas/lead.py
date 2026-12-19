"""Lead request and response schemas."""

from pydantic import BaseModel, EmailStr, Field


class LeadCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=40)
    company: str | None = Field(default=None, max_length=160)
    requirements: str = Field(min_length=1, max_length=4000)
    consent: bool
    conversation_id: str | None = Field(default=None, max_length=128)
    external_id: str | None = Field(default=None, max_length=128)
    lead_stage: str = Field(
        default="qualified_lead",
        pattern="^(qualified_lead|form_submitted_lead)$",
    )


class LeadResult(BaseModel):
    status: str
    lead_id: str | None

