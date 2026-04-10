"""Tests for mother patients via the unified patients router and alerts."""
import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}

VALID_MOTHER = {
    "type": "mother",
    "name": "Test Mother",
    "age": 28,
    "phone": "9876543210",
    "address": "123 Test Street",
    "due_date": None,
    "last_visit": None,
    "health_notes": "",
    "risk_level": "normal",
    "num_children": 1,
}


def test_create_mother_success():
    res = client.post("/api/patients/", headers=HEADERS, json=VALID_MOTHER)
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Test Mother"
    assert body["id"] > 0
    assert body["type"] == "mother"
    assert body["risk_level"] in ("normal", "moderate", "high")


def test_create_mother_high_risk_age():
    data = {**VALID_MOTHER, "name": "Young Mother", "age": 16, "health_notes": "anemia"}
    res = client.post("/api/patients/", headers=HEADERS, json=data)
    assert res.status_code == 200
    assert res.json()["risk_level"] == "high"


def test_create_mother_moderate_risk():
    data = {**VALID_MOTHER, "name": "Moderate Mother", "age": 36}
    res = client.post("/api/patients/", headers=HEADERS, json=data)
    assert res.status_code == 200
    assert res.json()["risk_level"] == "moderate"


def test_list_mothers():
    res = client.get("/api/patients/?type=mother", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    for p in res.json():
        assert p["type"] == "mother"


def test_list_mothers_with_pagination():
    res = client.get("/api/patients/?type=mother&limit=5&offset=0", headers=HEADERS)
    assert res.status_code == 200
    assert len(res.json()) <= 5


def test_get_mother_by_id():
    create_res = client.post("/api/patients/", headers=HEADERS, json=VALID_MOTHER)
    mother_id = create_res.json()["id"]
    res = client.get(f"/api/patients/{mother_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["id"] == mother_id


def test_get_mother_not_found():
    res = client.get("/api/patients/999999", headers=HEADERS)
    assert res.status_code == 404


def test_update_mother():
    create_res = client.post("/api/patients/", headers=HEADERS, json=VALID_MOTHER)
    mother_id = create_res.json()["id"]
    updated = {**VALID_MOTHER, "name": "Updated Mother", "phone": "1111111111"}
    res = client.put(f"/api/patients/{mother_id}", headers=HEADERS, json=updated)
    assert res.status_code == 200
    assert res.json()["name"] == "Updated Mother"


def test_update_mother_not_found():
    res = client.put("/api/patients/999999", headers=HEADERS, json=VALID_MOTHER)
    assert res.status_code == 404


def test_delete_mother():
    create_res = client.post("/api/patients/", headers=HEADERS, json=VALID_MOTHER)
    mother_id = create_res.json()["id"]
    res = client.delete(f"/api/patients/{mother_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"
    res2 = client.get(f"/api/patients/{mother_id}", headers=HEADERS)
    assert res2.status_code == 404


def test_delete_mother_not_found():
    res = client.delete("/api/patients/999999", headers=HEADERS)
    assert res.status_code == 404


def test_alerts_endpoint():
    res = client.get("/api/patients/alerts/all", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "alerts" in body
    assert isinstance(body["alerts"], list)


def test_alerts_include_high_risk():
    data = {**VALID_MOTHER, "name": "High Risk Alert", "age": 16, "health_notes": "diabetes anemia"}
    client.post("/api/patients/", headers=HEADERS, json=data)
    res = client.get("/api/patients/alerts/all", headers=HEADERS)
    body = res.json()
    high_risk_alerts = [a for a in body["alerts"] if a["type"] == "high_risk"]
    assert len(high_risk_alerts) > 0


def test_patients_stats_includes_mothers():
    res = client.get("/api/patients/stats/summary", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "total" in body
    assert "mothers_high_risk" in body
    assert "mothers_near_delivery_30d" in body


def test_create_mother_validation_invalid_risk_level():
    invalid = {**VALID_MOTHER, "risk_level": "extreme"}
    res = client.post("/api/patients/", headers=HEADERS, json=invalid)
    assert res.status_code == 422


def test_create_mother_validation_missing_name():
    invalid = {**VALID_MOTHER}
    del invalid["name"]
    res = client.post("/api/patients/", headers=HEADERS, json=invalid)
    assert res.status_code == 422


def test_create_mother_minimal_fields():
    minimal = {"type": "mother", "name": "Minimal Mother"}
    res = client.post("/api/patients/", headers=HEADERS, json=minimal)
    assert res.status_code == 200
    body = res.json()
    assert body["risk_level"] in ("normal", "moderate", "high")


def test_create_mother_with_due_date():
    data = {**VALID_MOTHER, "name": "Due Soon", "due_date": "2026-06-01"}
    res = client.post("/api/patients/", headers=HEADERS, json=data)
    assert res.status_code == 200
    assert res.json()["due_date"] == "2026-06-01"
