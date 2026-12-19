"""Secure lead persistence through Supabase."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime

from backend.app.schemas.lead import LeadCreate


@dataclass
class LeadService:
    client: object | None = None

    def create(self, lead: LeadCreate) -> str:
        if not lead.consent:
            raise ValueError("Explicit consent is required before creating a lead")
        if self.client is None:
            raise RuntimeError("Supabase is required to persist leads")

        dedup_key = lead.external_id or hashlib.sha256(
            (
                f"{lead.email.strip().casefold()}|"
                f"{lead.requirements.strip().casefold()}"
            ).encode()
        ).hexdigest()
        existing = (
            self.client.table("leads")
            .select("id")
            .eq("dedup_key", dedup_key)
            .limit(1)
            .execute()
        )
        existing_rows = existing.data or []
        if existing_rows and isinstance(existing_rows[0].get("id"), str):
            return str(existing_rows[0]["id"])

        existing_customer = (
            self.client.table("customers")
            .select("id")
            .eq("email", lead.email)
            .limit(1)
            .execute()
        )
        customer_rows = existing_customer.data or []
        if customer_rows and isinstance(customer_rows[0].get("id"), str):
            customer_id = str(customer_rows[0]["id"])
        else:
            customer_response = (
                self.client.table("customers")
                .insert(
                    {
                        "name": lead.name,
                        "email": lead.email,
                        "phone": lead.phone,
                        "company": lead.company,
                        "consent_at": datetime.now(UTC).isoformat(),
                        "consent_version": "v1",
                        "ceo_approved": False,
                    }
                )
                .execute()
            )
            rows = customer_response.data or []
            customer_id = rows[0].get("id") if rows else None

        lead_response = (
            self.client.table("leads")
            .insert(
                {
                    "customer_id": customer_id,
                    "status": "qualified",
                    "requirements": lead.requirements,
                    "source_url": "https://www.texitech.com/ai-sale-agent/",
                    "ceo_approved": False,
                    "conversation_id": lead.conversation_id,
                    "dedup_key": dedup_key,
                    "lead_stage": lead.lead_stage,
                }
            )
            .execute()
        )
        lead_rows = lead_response.data or []
        if lead_rows and isinstance(lead_rows[0].get("id"), str):
            return str(lead_rows[0]["id"])
        raise RuntimeError("Supabase did not return the lead identifier")

