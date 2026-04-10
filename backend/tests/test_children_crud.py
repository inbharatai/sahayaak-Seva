"""Tests for child patients via the unified patients router."""
import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}

VALID_CHILD = {
    "type": "child",
    "name": "Test Child",
    "age_months": 12,
    "weight": 9.5,
    "height": 74.0,
    "gender": "female",
    "guardian_name": "Parent",
    "guardian_phone": "9876543210",
    "notes": "healthy child",
}


def test_create_child_success():
    res = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD)
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Test Child"
    assert body["age_months"] == 12
    assert body["classification"] is not None
    assert body["id"] > 0
    assert body["type"] == "child"


def test_create_child_assigns_classification():
    res = client.post("/api/patients/", headers=HEADERS, json={
        **VALID_CHILD, "name": "Normal Child", "weight": 9.8
    })
    assert res.status_code == 200
    assert res.json()["classification"] == "normal"


def test_create_child_severe_underweight_classification():
    res = client.post("/api/patients/", headers=HEADERS, json={
        **VALID_CHILD, "name": "Severe Child", "age_months": 24, "weight": 6.0, "height": 80.0
    })
    assert res.status_code == 200
    assert res.json()["classification"] == "severe_underweight"


def test_list_children():
    res = client.get("/api/patients/?type=child", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    for p in res.json():
        assert p["type"] == "child"


def test_list_children_with_pagination():
    res = client.get("/api/patients/?type=child&limit=2&offset=0", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    assert len(res.json()) <= 2


def test_get_child_by_id():
    create_res = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD)
    child_id = create_res.json()["id"]
    res = client.get(f"/api/patients/{child_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["id"] == child_id


def test_get_child_not_found():
    res = client.get("/api/patients/999999", headers=HEADERS)
    assert res.status_code == 404


def test_update_child():
    create_res = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD)
    child_id = create_res.json()["id"]
    updated = {**VALID_CHILD, "name": "Updated Name", "weight": 10.5}
    res = client.put(f"/api/patients/{child_id}", headers=HEADERS, json=updated)
    assert res.status_code == 200
    assert res.json()["name"] == "Updated Name"


def test_update_child_not_found():
    res = client.put("/api/patients/999999", headers=HEADERS, json=VALID_CHILD)
    assert res.status_code == 404


def test_delete_child():
    create_res = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD)
    child_id = create_res.json()["id"]
    res = client.delete(f"/api/patients/{child_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"
    res2 = client.get(f"/api/patients/{child_id}", headers=HEADERS)
    assert res2.status_code == 404


def test_delete_child_not_found():
    res = client.delete("/api/patients/999999", headers=HEADERS)
    assert res.status_code == 404


def test_assess_growth():
    res = client.post("/api/patients/assess-growth", headers=HEADERS, json={
        "age_months": 12, "weight": 9.5, "height": 74.0, "gender": "female"
    })
    assert res.status_code == 200
    body = res.json()
    assert "classification" in body
    assert "advice" in body
    assert "weight_ratio" in body


def test_patients_stats_includes_children():
    res = client.get("/api/patients/stats/summary", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "total" in body
    assert "children_severe_underweight" in body
    assert "by_type" in body


def test_create_child_validation_missing_name():
    invalid = {**VALID_CHILD}
    del invalid["name"]
    res = client.post("/api/patients/", headers=HEADERS, json=invalid)
    assert res.status_code == 422


def test_create_child_validation_negative_weight():
    invalid = {**VALID_CHILD, "weight": -1}
    res = client.post("/api/patients/", headers=HEADERS, json=invalid)
    assert res.status_code == 422


def test_create_child_validation_age_too_high():
    invalid = {**VALID_CHILD, "age_months": 100}
    res = client.post("/api/patients/", headers=HEADERS, json=invalid)
    assert res.status_code == 422


def test_create_child_minimal_fields():
    minimal = {
        "type": "child",
        "name": "Minimal",
        "age_months": 6,
        "weight": 7.0,
        "height": 65.0,
    }
    res = client.post("/api/patients/", headers=HEADERS, json=minimal)
    assert res.status_code == 200
    assert res.json()["gender"] == "unknown"
