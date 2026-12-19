"""Chat API contract tests."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app


@pytest.mark.e2e
def test_chat_contract() -> None:
    response = TestClient(app).post("/api/v1/chat", json={"message": "Help me choose"})
    assert response.status_code == 200
    assert response.json()["reply"]
    assert isinstance(response.json()["sources"], list)
    assert "inquiry_form_url" in response.json()
    assert response.json()["inquiry_form_url"].startswith(
        "https://www.texitech.com/ai-sale-agent/"
    )
    assert "product_recommendations" in response.json()

