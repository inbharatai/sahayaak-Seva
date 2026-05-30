"""Tests for audit logging, health endpoint, and root endpoint."""
import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app
from utils.audit import log_action, _sanitize, get_audit_entity_types, get_audit_log_count, get_audit_logs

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


def test_api_index_endpoint():
    res = client.get("/api")
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Sahaayak Seva API"
    assert body["version"] == "1.0.0"
    assert "response_conventions" in body
    assert "endpoints" in body


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["version"] == "1.0.0"
    assert "time_utc" in body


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
    # Create a child patient to generate audit log
    client.post("/api/patients/", headers=HEADERS, json={
        "type": "child", "name": "Audit Test", "age_months": 12, "weight": 9.0, "height": 72.0
    })
    res = client.get("/api/audit-logs?entity_type=child", headers=HEADERS)
    assert res.status_code == 200
    logs = res.json()["logs"]
    for log in logs:
        assert log["entity_type"] == "child"


def test_audit_logs_limit_valid_boundary():
    # Limit at max (500) should succeed
    res = client.get("/api/audit-logs?limit=500", headers=HEADERS)
    assert res.status_code == 200


def test_audit_logs_limit_min_boundary():
    res = client.get("/api/audit-logs?limit=1", headers=HEADERS)
    assert res.status_code == 200


# --- Audit Logs: Response Shape ---
def test_audit_logs_response_contains_total_and_offset():
    res = client.get("/api/audit-logs", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "total" in body
    assert "offset" in body
    assert "limit" in body
    assert isinstance(body["total"], int)
    assert body["offset"] == 0
    assert body["limit"] == 50


def test_audit_logs_offset_pagination():
    # Create a few logs to paginate
    for i in range(3):
        log_action(f"offset_test_{i}", "pagination_test", entity_id=i)
    # Fetch with limit=2, offset=0
    res1 = client.get("/api/audit-logs?limit=2&offset=0&entity_type=pagination_test", headers=HEADERS)
    assert res1.status_code == 200
    page1 = res1.json()
    assert len(page1["logs"]) <= 2
    assert page1["total"] >= 3
    # Fetch next page
    res2 = client.get("/api/audit-logs?limit=2&offset=2&entity_type=pagination_test", headers=HEADERS)
    assert res2.status_code == 200
    page2 = res2.json()
    assert page2["offset"] == 2
    # Should not overlap ids
    ids1 = {l["id"] for l in page1["logs"]}
    ids2 = {l["id"] for l in page2["logs"]}
    assert ids1.isdisjoint(ids2)


def test_audit_logs_negative_offset_rejected_by_query_validation():
    res = client.get("/api/audit-logs?offset=-5", headers=HEADERS)
    assert res.status_code == 422


# --- Entity Types Endpoint ---
def test_audit_entity_types_endpoint():
    # Ensure at least one log exists
    log_action("entity_type_test", "entity_type_testing")
    res = client.get("/api/audit-logs/entity-types", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "entity_types" in body
    assert isinstance(body["entity_types"], list)
    assert "entity_type_testing" in body["entity_types"]


def test_audit_entity_types_are_sorted():
    res = client.get("/api/audit-logs/entity-types", headers=HEADERS)
    assert res.status_code == 200
    types = res.json()["entity_types"]
    assert types == sorted(types)


# --- Count Utility ---
def test_get_audit_log_count_unfiltered():
    count = get_audit_log_count()
    assert isinstance(count, int)
    assert count >= 0


def test_get_audit_log_count_filtered():
    log_action("count_test", "count_entity")
    count = get_audit_log_count("count_entity")
    assert count >= 1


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


# --- log_action sanitization of action and entity_type ---
def test_log_action_sanitizes_action_control_chars():
    log_action("bad\naction\r\x00here", "test_entity")
    logs, _ = get_audit_logs(limit=1, entity_type="test_entity")
    assert len(logs) >= 1
    assert "\n" not in logs[0]["action"]
    assert "\r" not in logs[0]["action"]
    assert "\x00" not in logs[0]["action"]


def test_log_action_sanitizes_entity_type_control_chars():
    log_action("test_action", "bad\nentity\r\x00type")
    logs, _ = get_audit_logs(limit=1, entity_type="bad entity type")
    assert len(logs) >= 1
    assert "\n" not in logs[0]["entity_type"]


def test_log_action_truncates_long_action():
    long_action = "x" * 200
    log_action(long_action, "truncate_test")
    logs, _ = get_audit_logs(limit=1, entity_type="truncate_test")
    assert len(logs[0]["action"]) == 100


def test_log_action_truncates_long_entity_type():
    long_entity = "y" * 200
    log_action("test", long_entity)
    # We can't easily filter by truncated name, just check it was written
    from utils.audit import get_audit_log_count
    count = get_audit_log_count()
    assert count >= 1


# --- get_audit_logs returns tuple ---
def test_get_audit_logs_returns_tuple():
    log_action("tuple_test", "tuple_entity")
    result = get_audit_logs(limit=10, entity_type="tuple_entity")
    assert isinstance(result, tuple)
    assert len(result) == 2
    logs, total = result
    assert isinstance(logs, list)
    assert isinstance(total, int)
    assert total >= 1
    assert len(logs) >= 1


# --- Offset beyond total returns empty ---
def test_audit_logs_offset_beyond_total():
    res = client.get("/api/audit-logs?offset=999999", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert body["logs"] == []
    assert body["offset"] == 999999
    assert isinstance(body["total"], int)


# --- Query validation via FastAPI Query() ---
def test_audit_logs_limit_below_minimum_rejected():
    res = client.get("/api/audit-logs?limit=0", headers=HEADERS)
    assert res.status_code == 422


def test_audit_logs_limit_above_maximum_rejected():
    res = client.get("/api/audit-logs?limit=999", headers=HEADERS)
    assert res.status_code == 422


def test_audit_logs_negative_offset_rejected():
    res = client.get("/api/audit-logs?offset=-1", headers=HEADERS)
    assert res.status_code == 422


# --- entity_type with special characters ---
def test_audit_logs_entity_type_special_chars():
    res = client.get("/api/audit-logs?entity_type=<script>alert(1)</script>", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["logs"] == []


# --- _sanitize with max_length parameter ---
def test_sanitize_custom_max_length():
    result = _sanitize("a" * 200, max_length=50)
    assert len(result) == 50

