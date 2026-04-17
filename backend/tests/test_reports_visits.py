"""Comprehensive tests for the Reports & Visits router (dashboard stats)."""
import os
import json
import pytest

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}

VALID_VISIT = {
    "visit_type": "home_visit",
    "mother_id": None,
    "child_id": None,
    "visit_date": "2026-03-15",
    "notes": "routine check",
    "worker_name": "Anita",
    "location": "Village A",
}

VALID_REPORT = {
    "report_type": "daily",
    "title": "Daily Report",
    "content": "Summary of activities",
    "children_count": 5,
    "mothers_count": 3,
    "visits_count": 8,
    "worker_name": "Anita",
    "report_date": "2026-03-15",
}


# --- Visits ---
def test_create_visit():
    res = client.post("/api/reports/visits", headers=HEADERS, json=VALID_VISIT)
    assert res.status_code == 200
    body = res.json()
    assert body["visit_type"] == "home_visit"
    assert body["id"] > 0


def test_create_visit_with_valid_mother():
    # Create a mother patient first
    mother_res = client.post("/api/patients/", headers=HEADERS, json={
        "type": "mother", "name": "Visit Mother"
    })
    mother_id = mother_res.json()["id"]
    visit = {**VALID_VISIT, "mother_id": mother_id}
    res = client.post("/api/reports/visits", headers=HEADERS, json=visit)
    assert res.status_code == 200
    assert res.json()["mother_id"] == mother_id


def test_create_visit_with_valid_child():
    child_res = client.post("/api/patients/", headers=HEADERS, json={
        "type": "child", "name": "Visit Child", "age_months": 12, "weight": 9.0, "height": 72.0
    })
    child_id = child_res.json()["id"]
    visit = {**VALID_VISIT, "child_id": child_id}
    res = client.post("/api/reports/visits", headers=HEADERS, json=visit)
    assert res.status_code == 200
    assert res.json()["child_id"] == child_id


def test_create_visit_rejects_invalid_mother_id():
    visit = {**VALID_VISIT, "mother_id": 999999}
    res = client.post("/api/reports/visits", headers=HEADERS, json=visit)
    assert res.status_code == 400


def test_create_visit_rejects_invalid_child_id():
    visit = {**VALID_VISIT, "child_id": 999999}
    res = client.post("/api/reports/visits", headers=HEADERS, json=visit)
    assert res.status_code == 400


def test_list_visits():
    res = client.get("/api/reports/visits", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_list_visits_with_pagination():
    res = client.get("/api/reports/visits?limit=2&offset=0", headers=HEADERS)
    assert res.status_code == 200
    assert len(res.json()) <= 2


def test_delete_visit():
    create_res = client.post("/api/reports/visits", headers=HEADERS, json=VALID_VISIT)
    visit_id = create_res.json()["id"]
    res = client.delete(f"/api/reports/visits/{visit_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"


def test_delete_visit_not_found():
    res = client.delete("/api/reports/visits/999999", headers=HEADERS)
    assert res.status_code == 404


# --- Reports ---
def test_create_report():
    res = client.post("/api/reports/", headers=HEADERS, json=VALID_REPORT)
    assert res.status_code == 200
    body = res.json()
    assert body["title"] == "Daily Report"
    assert body["report_type"] == "daily"


def test_list_reports():
    res = client.get("/api/reports/", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_get_report():
    create_res = client.post("/api/reports/", headers=HEADERS, json=VALID_REPORT)
    report_id = create_res.json()["id"]
    res = client.get(f"/api/reports/{report_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["id"] == report_id


def test_get_report_not_found():
    res = client.get("/api/reports/999999", headers=HEADERS)
    assert res.status_code == 404


def test_delete_report():
    create_res = client.post("/api/reports/", headers=HEADERS, json=VALID_REPORT)
    report_id = create_res.json()["id"]
    res = client.delete(f"/api/reports/{report_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"


def test_delete_report_not_found():
    res = client.delete("/api/reports/999999", headers=HEADERS)
    assert res.status_code == 404


def test_create_report_validation_missing_title():
    invalid = {**VALID_REPORT}
    del invalid["title"]
    res = client.post("/api/reports/", headers=HEADERS, json=invalid)
    assert res.status_code == 422


# --- Dashboard Stats ---
def test_dashboard_stats():
    res = client.get("/api/reports/dashboard/stats", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "children_count" in body
    assert "mothers_count" in body
    assert "visits_count" in body
    assert "reports_count" in body
    assert "documents_count" in body
    assert "notes_count" in body
    assert "recent_visits" in body
    assert isinstance(body["recent_visits"], list)


def test_daily_summary_route_not_shadowed():
    res = client.get("/api/reports/daily-summary", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "date" in body
    assert "narrative" in body


def test_survey_analytics_aggregates_sentiment():
    survey_positive = {
        "summary": "Routine follow-up, all vitals normal",
        "urgency": "low",
        "follow_up_needed": False,
        "health_concerns": [],
    }
    survey_negative = {
        "summary": "Needs urgent referral",
        "urgency": "high",
        "follow_up_needed": True,
        "health_concerns": ["fever"],
    }
    feedback_negative = {
        "summary": "Service delays reported",
        "overall_sentiment": "negative",
    }

    payloads = [
        {"report_type": "survey", "title": "Survey 1", "content": json.dumps(survey_positive), "report_date": "2026-04-01"},
        {"report_type": "survey", "title": "Survey 2", "content": json.dumps(survey_negative), "report_date": "2026-04-01"},
        {"report_type": "feedback", "title": "Feedback 1", "content": json.dumps(feedback_negative), "report_date": "2026-04-02"},
    ]

    for payload in payloads:
        resp = client.post("/api/reports/", json=payload, headers=HEADERS)
        assert resp.status_code == 200

    analytics = client.get("/api/reports/survey-analytics", headers=HEADERS)
    assert analytics.status_code == 200
    data = analytics.json()

    assert data["total"] >= 3
    assert data["source_counts"]["survey"] >= 2
    assert data["source_counts"]["feedback"] >= 1
    assert data["sentiment_counts"]["positive"] >= 1
    assert data["sentiment_counts"]["negative"] >= 2
    assert data["percentages"]["positive"] == pytest.approx((data["sentiment_counts"]["positive"] / data["total"]) * 100, rel=1e-2)
    assert data["percentages"]["negative"] == pytest.approx((data["sentiment_counts"]["negative"] / data["total"]) * 100, rel=1e-2)
    assert len(data["trend"]) >= 1
