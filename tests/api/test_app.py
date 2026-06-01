from __future__ import annotations

from fastapi.testclient import TestClient

from visorag.api.app import create_app
from visorag.config import Config


def test_health_endpoint_does_not_require_auth() -> None:
    client = TestClient(create_app(Config(api_token="secret")))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_query_requires_bearer_token() -> None:
    client = TestClient(create_app(Config(api_token="secret")))
    response = client.post(
        "/query",
        files={"file": ("invoice.pdf", b"pdf", "application/pdf")},
        data={"query": "What is total?"},
    )
    assert response.status_code == 401
    assert response.json()["error"] == "unauthorized"


def test_query_uses_processor_and_preserves_clean_json() -> None:
    def fake_processor(file_bytes, filename, query, document_type, query_type, top_k):
        assert file_bytes == b"pdf"
        assert filename == "invoice.pdf"
        assert query == "Extract total"
        assert document_type == "pdf"
        assert query_type == "extraction"
        assert top_k == 3
        return {"total_due": 6610.95}

    client = TestClient(create_app(Config(api_token="secret"), processor=fake_processor))
    response = client.post(
        "/query",
        headers={"Authorization": "Bearer secret"},
        files={"file": ("invoice.pdf", b"pdf", "application/pdf")},
        data={"query": "Extract total", "query_type": "extraction", "top_k": "3"},
    )
    assert response.status_code == 200
    assert response.json() == {"total_due": 6610.95}


def test_query_surfaces_pipeline_error_status() -> None:
    def fake_processor(*args, **kwargs):
        return {"request_id": "abc", "__status__": 422, "error": "empty_document", "detail": "bad"}

    client = TestClient(create_app(Config(api_token="secret"), processor=fake_processor))
    response = client.post(
        "/query",
        headers={"Authorization": "Bearer secret"},
        files={"file": ("invoice.pdf", b"pdf", "application/pdf")},
        data={"query": "Extract total"},
    )
    assert response.status_code == 422
    assert response.json() == {"request_id": "abc", "error": "empty_document", "detail": "bad"}
