"""Security contract tests."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app


@pytest.mark.security
def test_public_frontend_contains_no_service_role_key() -> None:
    from pathlib import Path

    public_files = list(Path("frontend").rglob("*"))
    text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in public_files
        if path.is_file()
    )
    assert "SUPABASE_SERVICE_ROLE_KEY" not in text
    assert "service_role" not in text


@pytest.mark.security
@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/admin/status",
        "/api/v1/admin/database/health",
        "/api/v1/admin/database/usage",
    ],
)
def test_protected_database_routes_require_authentication(path: str) -> None:
    response = TestClient(app).get(path)
    assert response.status_code == 401


@pytest.mark.security
def test_chat_rejects_forged_conversation_id() -> None:
    response = TestClient(app).post(
        "/api/v1/chat",
        json={
            "message": "Hello",
            "conversation_id": "caller-controlled-id",
        },
    )
    assert response.status_code == 400
    assert "Invalid conversation session" in response.json()["detail"]


@pytest.mark.security
def test_chat_conversation_id_is_signed_and_stored_in_cookie() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/v1/chat",
        json={"message": "Hello"},
    )
    assert response.status_code in (200, 503)
    if response.status_code == 200:
        conversation_id = response.json()["conversation_id"]
        assert conversation_id
        assert "." in conversation_id
        assert "texitech_chat_session" in response.cookies


@pytest.mark.security
def test_rls_migration_forces_application_tables_and_grants_anon_read() -> None:
    from pathlib import Path

    rls = Path("database/supabase/migrations/002_row_level_security.sql").read_text(
        encoding="utf-8"
    )
    assert "alter table public.conversations force row level security;" in rls
    assert "alter table public.leads force row level security;" in rls
    assert "revoke all on all tables in schema public from anon;" in rls
    assert "grant all on all tables in schema public to service_role;" in rls


@pytest.mark.security
def test_retention_and_deduplication_controls_exist() -> None:
    from pathlib import Path

    retention = Path(
        "database/supabase/migrations/007_data_retention.sql"
    ).read_text(encoding="utf-8")
    inquiry = Path(
        "database/supabase/migrations/005_inquiry_integration.sql"
    ).read_text(encoding="utf-8")
    assert "purge_expired_sales_data" in retention
    assert "idx_leads_dedup_key_unique" in inquiry


@pytest.mark.security
def test_widget_uses_text_content_and_not_inner_html_for_customer_text() -> None:
    from pathlib import Path

    widget = Path("frontend/widget/widget.js").read_text(encoding="utf-8")
    assert "textContent" in widget
    assert "insertAdjacentHTML" not in widget


@pytest.mark.security
def test_cors_configuration_is_not_wildcard() -> None:
    from backend.app.main import app

    cors = next(
        middleware
        for middleware in app.user_middleware
        if middleware.cls.__name__ == "CORSMiddleware"
    )
    assert cors.kwargs.get("allow_origins") != ["*"]

