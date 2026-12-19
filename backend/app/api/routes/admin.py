"""Protected Supabase-backed administration API."""

from __future__ import annotations

import csv
import io
import json
from collections import Counter
from datetime import UTC, date, datetime
from typing import Annotated, cast

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as http_status
from fastapi.responses import StreamingResponse
from supabase import Client

from auth.service import AuthenticatedUser
from backend.app.api.deps import (
    require_dashboard_reader,
    require_dashboard_role,
    require_developer,
)
from database.supabase.client import SupabaseClient
from database.supabase.monitor import DatabaseMonitor

router = APIRouter(tags=["admin"])


def _client() -> Client:
    return SupabaseClient().create()


def _table_rows(
    table: str,
    *,
    select: str = "*",
    page_size: int = 1000,
    role: str = "developer",
) -> list[dict[str, object]]:
    client = _client()
    rows: list[dict[str, object]] = []
    offset = 0
    while True:
        response = (
            client.table(table)
            .select(select)
            .range(offset, offset + page_size - 1)
            .execute()
        )
        page = cast(list[dict[str, object]], response.data)
        if role == "ceo":
            if table in {
                "customers",
                "leads",
                "conversations",
            }:
                page = [
                    row
                    for row in page
                    if row.get("ceo_approved") is True
                ]
            elif table == "analytics_events":
                page = [
                    row
                    for row in page
                    if row.get("ceo_visible") is True
                ]
        rows.extend(page)
        if len(page) < page_size:
            return rows
        offset += page_size


def _date_bounds(
    date_from: str | None,
    date_to: str | None,
) -> tuple[datetime | None, datetime | None]:
    start = _parse_date(date_from, end_of_day=False)
    end = _parse_date(date_to, end_of_day=True)
    return start, end


def _parse_date(value: str | None, *, end_of_day: bool) -> datetime | None:
    if not value:
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Date filters must use YYYY-MM-DD",
        ) from exc
    moment = datetime.combine(
        parsed,
        datetime.max.time() if end_of_day else datetime.min.time(),
    )
    return moment.replace(tzinfo=UTC)


def _in_date_range(
    row: dict[str, object],
    field: str,
    start: datetime | None,
    end: datetime | None,
) -> bool:
    value = row.get(field)
    if not value:
        return start is None and end is None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    if start and parsed < start:
        return False
    if end and parsed > end:
        return False
    return True


def _contains(row: dict[str, object], terms: list[str]) -> bool:
    if not terms:
        return True
    haystack = " ".join(
        str(value)
        for value in row.values()
        if isinstance(value, (str, int, float))
    ).casefold()
    return all(term in haystack for term in terms)


def _csv_cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        text = json.dumps(
            value,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    else:
        text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def _csv_response(filename: str, rows: list[dict[str, object]]) -> StreamingResponse:
    output = io.StringIO()
    fieldnames = sorted(
        {key for row in rows for key in row.keys()}
    )
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                key: _csv_cell(value)
                for key, value in row.items()
            }
        )
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
        },
    )


@router.get("/status")
def status(
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
) -> dict[str, str]:
    return {
        "status": "ok",
        "user_id": user.id,
        "role": require_dashboard_role(user),
    }


@router.get("/database/health")
def database_health(
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
) -> dict[str, object]:
    return DatabaseMonitor().health()


@router.get("/database/usage")
def database_usage(
    user: Annotated[AuthenticatedUser, Depends(require_developer)],
) -> list[dict[str, object]]:
    return DatabaseMonitor().usage()


@router.get("/overview")
def overview(
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
) -> dict[str, object]:
    role = require_dashboard_role(user)
    start, end = _date_bounds(date_from, date_to)
    conversations = [
        row
        for row in _table_rows("conversations", role=role)
        if _in_date_range(row, "created_at", start, end)
    ]
    leads = [
        row
        for row in _table_rows("leads", role=role)
        if _in_date_range(row, "created_at", start, end)
    ]
    analytics = [
        row
        for row in _table_rows("analytics_events", role=role)
        if _in_date_range(row, "occurred_at", start, end)
    ]

    visitor_ids = {
        str(row["session_id"])
        for row in analytics
        if row.get("session_id")
    }
    if not visitor_ids:
        visitor_ids = {
            str(row["id"])
            for row in conversations
            if row.get("id")
        }

    interested = sum(
        1
        for lead in leads
        if str(lead.get("lead_stage", "")).casefold()
        in ("interested_customer", "qualified_lead", "form_submitted_lead")
    )
    qualified = sum(
        1
        for lead in leads
        if str(lead.get("lead_stage", "")).casefold()
        in ("qualified_lead", "form_submitted_lead")
    )
    submitted = sum(
        1
        for lead in leads
        if str(lead.get("lead_stage", "")).casefold()
        == "form_submitted_lead"
    )
    conversion_rate = (
        round((submitted / interested) * 100, 2)
        if interested
        else 0.0
    )

    return {
        "date_range": {
            "from": date_from,
            "to": date_to,
        },
        "total_visitors": len(visitor_ids),
        "total_conversations": len(conversations),
        "interested_customers": interested,
        "qualified_leads": qualified,
        "existing_form_submissions": submitted,
        "conversion_rate": conversion_rate,
        "conversion_formula": (
            "existing form submissions / interested customers x 100"
        ),
        "conversion_denominator": interested,
        "conversion_numerator": submitted,
    }


@router.get("/leads")
def leads(
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
    search: str = "",
    status_filter: str = Query(default="", alias="status"),
    lead_stage: str = "",
    lead_source: str = "",
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
) -> dict[str, object]:
    role = require_dashboard_role(user)
    start, end = _date_bounds(date_from, date_to)
    customers = _table_rows("customers", role=role)
    customer_by_id = {
        str(row["id"]): row
        for row in customers
        if row.get("id")
    }
    filtered: list[dict[str, object]] = []
    terms = [term for term in search.casefold().split() if term]

    for lead in _table_rows("leads", role=role):
        if not _in_date_range(lead, "created_at", start, end):
            continue
        if (
            status_filter
            and str(lead.get("status", "")).casefold()
            != status_filter.casefold()
        ):
            continue
        if (
            lead_stage
            and str(lead.get("lead_stage", "")).casefold()
            != lead_stage.casefold()
        ):
            continue
        source_url = str(lead.get("source_url") or "")
        source = (
            "Existing inquiry form"
            if "ai-sale-agent" in source_url
            else "Conversation"
            if source_url
            else "Unknown"
        )
        if lead_source and source.casefold() != lead_source.casefold():
            continue
        customer = customer_by_id.get(str(lead.get("customer_id")))
        enriched = dict(lead)
        enriched["customer"] = customer or None
        enriched["lead_source"] = source
        if not _contains(enriched, terms):
            continue
        filtered.append(enriched)

    filtered.sort(
        key=lambda row: str(row.get("created_at") or ""),
        reverse=True,
    )
    offset = (page - 1) * page_size
    return {
        "items": filtered[offset:offset + page_size],
        "total": len(filtered),
        "page": page,
        "page_size": page_size,
        "pages": max(1, (len(filtered) + page_size - 1) // page_size),
    }


@router.get("/conversations")
def conversations(
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
    search: str = "",
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
) -> dict[str, object]:
    role = require_dashboard_role(user)
    start, end = _date_bounds(date_from, date_to)
    customers = _table_rows("customers", role=role)
    customer_by_id = {
        str(row["id"]): row
        for row in customers
        if row.get("id")
    }
    messages = _table_rows("messages", role=role)
    messages_by_conversation: dict[str, list[dict[str, object]]] = {}
    approved_conversation_ids: set[str] | None = None
    if role == "ceo":
        approved_conversation_ids = {
            str(row["id"])
            for row in _table_rows("conversations", role="ceo")
            if row.get("id")
        }
    for message in messages:
        conversation_id = str(message.get("conversation_id") or "")
        if (
            approved_conversation_ids is not None
            and conversation_id not in approved_conversation_ids
        ):
            continue
        if conversation_id:
            messages_by_conversation.setdefault(conversation_id, []).append(message)

    filtered: list[dict[str, object]] = []
    terms = [term for term in search.casefold().split() if term]
    for conversation in _table_rows("conversations", role=role):
        if not _in_date_range(conversation, "created_at", start, end):
            continue
        conversation_id = str(conversation.get("id") or "")
        conversation_messages = sorted(
            messages_by_conversation.get(conversation_id, []),
            key=lambda row: str(row.get("created_at") or ""),
        )
        customer = customer_by_id.get(str(conversation.get("customer_id")))
        enriched = dict(conversation)
        enriched["customer"] = customer or None
        enriched["messages"] = conversation_messages
        enriched["message_count"] = len(conversation_messages)
        if not _contains(enriched, terms):
            continue
        filtered.append(enriched)

    filtered.sort(
        key=lambda row: str(row.get("updated_at") or row.get("created_at") or ""),
        reverse=True,
    )
    offset = (page - 1) * page_size
    return {
        "items": filtered[offset:offset + page_size],
        "total": len(filtered),
        "page": page,
        "page_size": page_size,
        "pages": max(1, (len(filtered) + page_size - 1) // page_size),
    }


@router.get("/demand")
def product_demand(
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
) -> dict[str, object]:
    role = require_dashboard_role(user)
    start, end = _date_bounds(date_from, date_to)
    products = _table_rows("products")
    leads = [
        row
        for row in _table_rows("leads", role=role)
        if _in_date_range(row, "created_at", start, end)
    ]
    approved_conversation_ids: set[str] | None = None
    if role == "ceo":
        approved_conversation_ids = {
            str(row["id"])
            for row in _table_rows("conversations", role="ceo")
            if row.get("id")
        }
    messages = []
    for row in _table_rows("messages"):
        conversation_id = str(row.get("conversation_id") or "")
        if (
            approved_conversation_ids is not None
            and conversation_id not in approved_conversation_ids
        ):
            continue
        if _in_date_range(row, "created_at", start, end):
            messages.append(row)
    text = " ".join(
        str(row.get("requirements") or "")
        for row in leads
    ) + " " + " ".join(
        str(row.get("content") or "")
        for row in messages
    )
    counts = Counter(
        product["name"]
        for product in products
        if product.get("name")
        and str(product["name"]).casefold() in text.casefold()
    )
    items = [
        {"name": name, "requests": count}
        for name, count in counts.most_common(20)
    ]
    return {"items": items, "source": "Real leads and conversation messages"}


@router.get("/services")
def requested_services(
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
) -> dict[str, object]:
    role = require_dashboard_role(user)
    start, end = _date_bounds(date_from, date_to)
    leads = [
        row
        for row in _table_rows("leads", role=role)
        if _in_date_range(row, "created_at", start, end)
    ]
    approved_conversation_ids: set[str] | None = None
    if role == "ceo":
        approved_conversation_ids = {
            str(row["id"])
            for row in _table_rows("conversations", role="ceo")
            if row.get("id")
        }
    messages = []
    for row in _table_rows("messages"):
        conversation_id = str(row.get("conversation_id") or "")
        if (
            approved_conversation_ids is not None
            and conversation_id not in approved_conversation_ids
        ):
            continue
        if _in_date_range(row, "created_at", start, end):
            messages.append(row)
    text = " ".join(
        str(row.get("requirements") or "")
        for row in leads
    ) + " " + " ".join(
        str(row.get("content") or "")
        for row in messages
    )
    keywords = (
        "AI Sales Agent",
        "Document Management",
        "Business IT",
        "Cloud",
        "Paperless",
        "Cybersecurity",
        "ERP",
        "Live Chat",
        "WhatsApp",
    )
    lower = text.casefold()
    items = [
        {"name": keyword, "requests": lower.count(keyword.casefold())}
        for keyword in keywords
        if lower.count(keyword.casefold()) > 0
    ]
    items.sort(key=lambda row: int(row["requests"]), reverse=True)
    return {
        "items": items,
        "source": "Real lead requirements and conversation messages",
    }


@router.get("/crawl-status")
def crawl_status(
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
) -> dict[str, object]:
    role = require_dashboard_role(user)
    if role != "developer":
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Developer role is required",
        )
    jobs = _table_rows("crawl_jobs")
    logs = _table_rows("crawl_logs")
    return {
        "jobs": sorted(
            jobs,
            key=lambda row: str(row.get("created_at") or ""),
            reverse=True,
        ),
        "recent_logs": sorted(
            logs,
            key=lambda row: str(row.get("created_at") or ""),
            reverse=True,
        )[:50],
    }


@router.get("/knowledge-status")
def knowledge_status(
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
) -> dict[str, object]:
    require_dashboard_role(user)
    documents = _table_rows("knowledge_documents")
    status_counts = Counter(
        str(row.get("status") or "unknown")
        for row in documents
    )
    stale = sum(
        1
        for row in documents
        if str(row.get("status") or "").casefold() == "stale"
    )
    return {
        "documents": len(documents),
        "stale": stale,
        "status_counts": dict(status_counts),
        "items": sorted(
            documents,
            key=lambda row: str(row.get("updated_at") or ""),
            reverse=True,
        )[:100],
    }


@router.get("/export/{kind}")
def export_report(
    kind: str,
    user: Annotated[AuthenticatedUser, Depends(require_dashboard_reader)],
) -> StreamingResponse:
    role = require_dashboard_role(user)
    allowed = {
        "leads": "leads",
        "conversations": "conversations",
        "customers": "customers",
        "crawls": "crawl_jobs",
        "knowledge": "knowledge_documents",
    }
    if kind not in allowed:
        return StreamingResponse(
            iter(["Unsupported report"]),
            status_code=400,
            media_type="text/plain",
        )
    if role == "ceo" and kind in {"crawls"}:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Developer role is required",
        )
    rows = _table_rows(allowed[kind], role=role)
    return _csv_response(f"texitech-{kind}.csv", rows)

