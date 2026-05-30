"""Tests for non-breaking strict error envelope opt-in behavior."""
import os

from fastapi.testclient import TestClient

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


def test_legacy_error_shape_by_default():
    """Without opt-in, error payload should remain legacy FastAPI style."""
    res = client.get("/api/tasks/999999/ical", headers=HEADERS)
    assert res.status_code == 404
    body = res.json()
    assert "detail" in body
    assert "error" not in body


def test_strict_error_shape_opt_in_via_query():
    res = client.get("/api/tasks/999999/ical?error_format=strict", headers=HEADERS)
    assert res.status_code == 404
    body = res.json()
    assert "error" in body
    assert body["error"]["status"] == 404
    assert body["error"]["code"] == "not_found"
    assert "request_id" in body["error"]


def test_strict_error_shape_opt_in_via_header_for_validation():
    res = client.post(
        "/api/tasks/",
        headers={**HEADERS, "x-error-format": "strict"},
        json={"title": "", "due_at": "invalid-date"},
    )
    assert res.status_code == 422
    body = res.json()
    assert "error" in body
    assert body["error"]["status"] == 422
    assert body["error"]["code"] == "validation_error"
    assert "details" in body["error"]


def test_strict_error_shape_for_auth_failure_from_middleware():
    res = client.get("/api/tasks/?error_format=strict")
    assert res.status_code == 401
    body = res.json()
    assert body["error"]["code"] == "unauthorized"
    assert body["error"]["status"] == 401
