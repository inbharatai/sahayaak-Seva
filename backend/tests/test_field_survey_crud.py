"""Tests for the Field Survey CRUD router."""
import os
import uuid

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


def _survey_payload(response_id=None):
    return {
        "response_id": response_id or str(uuid.uuid4()),
        "date_time": "2025-06-15T10:00:00",
        "rha_name": "Test Worker",
        "rha_email": "test@example.com",
        "branch_name": "HQ",
        "village_name": "Test Village",
        "patient_name": "Survey Patient",
        "patient_gender": "Male",
        "patient_age": 35,
        "patient_mobile_number": "9876543210",
        "present_absent": "Present",
        "under_treatment": "RHCF",
        "aware_of_rhcf": "Y",
        "patient_illness": "fever",
    }


def test_create_field_survey():
    payload = _survey_payload()
    res = client.post("/api/field-survey/", headers=HEADERS, json=payload)
    assert res.status_code == 201
    body = res.json()
    assert body["response_id"] == payload["response_id"]
    assert body["patient_name"] == "Survey Patient"


def test_create_duplicate_response_id():
    rid = str(uuid.uuid4())
    client.post("/api/field-survey/", headers=HEADERS, json=_survey_payload(rid))
    res = client.post("/api/field-survey/", headers=HEADERS, json=_survey_payload(rid))
    assert res.status_code == 409


def test_list_field_surveys():
    res = client.get("/api/field-survey/", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_list_field_surveys_pagination():
    res = client.get("/api/field-survey/?limit=2&offset=0", headers=HEADERS)
    assert res.status_code == 200
    assert len(res.json()) <= 2


def test_get_field_survey_by_response_id():
    rid = str(uuid.uuid4())
    client.post("/api/field-survey/", headers=HEADERS, json=_survey_payload(rid))
    res = client.get(f"/api/field-survey/{rid}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["response_id"] == rid


def test_get_nonexistent_survey():
    res = client.get("/api/field-survey/nonexistent-id", headers=HEADERS)
    assert res.status_code == 404


def test_delete_field_survey():
    rid = str(uuid.uuid4())
    client.post("/api/field-survey/", headers=HEADERS, json=_survey_payload(rid))
    res = client.delete(f"/api/field-survey/{rid}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"
    # Verify gone
    get = client.get(f"/api/field-survey/{rid}", headers=HEADERS)
    assert get.status_code == 404


def test_delete_nonexistent_survey():
    res = client.delete("/api/field-survey/nonexistent-id", headers=HEADERS)
    assert res.status_code == 404


def test_create_survey_validation():
    """Missing required response_id should fail."""
    res = client.post("/api/field-survey/", headers=HEADERS, json={
        "date_time": "2025-06-15T10:00:00",
    })
    assert res.status_code == 422
