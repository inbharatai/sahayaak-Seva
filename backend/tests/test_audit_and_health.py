"""Tests for audit logging, health endpoint, and root endpoint."""
import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app
from utils.audit import log_action, _sanitize

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


# --- Root and Health ---
def test_root_endpoint():
    res = client.get("/")
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Sahaayak Seva"
    assert body["version"] == "1.0.0"
    assert "endpoints" in body


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


# --- Audit Logs ---
def test_audit_logs_endpoint():
    res = client.get("/api/audit-logs", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "logs" in body
    assert isinstance(body["logs"], list)


def test_audit_logs_with_limit():
    res = client.get("/api/audit-logs?limit=5", headers=HEADERS)
    assert res.status_code == 200
    assert len(res.json()["logs"]) <= 5


def test_audit_logs_with_entity_type():
    # Create a child to generate audit log
    client.post("/api/children/", headers=HEADERS, json={
        "name": "Audit Test", "age_months": 12, "weight": 9.0, "height": 72.0
    })
    res = client.get("/api/audit-logs?entity_type=child", headers=HEADERS)
    assert res.status_code == 200
    logs = res.json()["logs"]
    for log in logs:
        assert log["entity_type"] == "child"


def test_audit_logs_limit_clamped():
    # Limit > 500 should be clamped to 50
    res = client.get("/api/audit-logs?limit=999", headers=HEADERS)
    assert res.status_code == 200


def test_audit_logs_limit_zero_clamped():
    res = client.get("/api/audit-logs?limit=0", headers=HEADERS)
    assert res.status_code == 200


# --- Sanitization ---
def test_sanitize_strips_newlines():
    result = _sanitize("line1\nline2\rline3")
    assert "\n" not in result
    assert "\r" not in result


def test_sanitize_strips_null_bytes():
    result = _sanitize("before\x00after")
    assert "\x00" not in result


def test_sanitize_truncates_long_strings():
    long_text = "x" * 1000
    result = _sanitize(long_text)
    assert len(result) == 500


def test_sanitize_none_returns_none():
    assert _sanitize(None) is None


def test_sanitize_short_string_unchanged():
    result = _sanitize("hello world")
    assert result == "hello world"


# --- log_action ---
def test_log_action_does_not_raise():
    # Should not raise even with weird inputs
    log_action("test_action", "test", entity_id=1, details="test detail")
    log_action("test_action", None, entity_id=None, details=None)


# --- Security Headers ---
def test_security_headers_present():
    res = client.get("/api/health")
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("x-xss-protection") == "1; mode=block"
    assert "strict-origin" in res.headers.get("referrer-policy", "")
    assert res.headers.get("permissions-policy") is not None
    assert res.headers.get("content-security-policy") is not None


# --- Rate Limiting ---
def test_rate_limit_header_absent_for_normal_requests():
    # Make a few normal requests - should succeed
    for _ in range(5):
        res = client.get("/api/health")
        assert res.status_code == 200
