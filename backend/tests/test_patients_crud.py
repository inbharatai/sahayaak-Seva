"""Comprehensive tests for the Patients router (unified beneficiaries)."""
import json
import os
from unittest.mock import patch

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from database import get_db
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}

MINIMAL_JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 50 + b"\xff\xd9"

VALID_CHILD_PATIENT = {
    "type": "child",
    "name": "Test Child Patient",
    "age": 2,
    "age_months": 24,
    "gender": "female",
    "weight": 10.5,
    "height": 82.0,
    "guardian_name": "Parent Name",
    "guardian_phone": "9876543210",
    "notes": "test notes",
}

VALID_MOTHER_PATIENT = {
    "type": "mother",
    "name": "Test Mother Patient",
    "age": 28,
    "gender": "female",
    "phone": "9876543210",
    "address": "Village X",
    "due_date": "2025-09-15",
    "health_notes": "normal pregnancy",
    "num_children": 1,
}


def test_create_child_patient():
    res = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD_PATIENT)
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Test Child Patient"
    assert body["type"] == "child"
    assert body["classification"] is not None
    assert body["id"] > 0


def test_create_child_missing_required_fields():
    """Child patient without weight/height/age_months should fail."""
    res = client.post("/api/patients/", headers=HEADERS, json={
        "type": "child", "name": "No Weight", "age": 2,
    })
    assert res.status_code == 422


def test_create_mother_patient():
    res = client.post("/api/patients/", headers=HEADERS, json=VALID_MOTHER_PATIENT)
    assert res.status_code == 200
    body = res.json()
    assert body["type"] == "mother"
    assert body["risk_level"] in ("normal", "moderate", "high")


def test_create_mother_high_risk():
    """Mother with age <18 and diabetes in notes should be high risk."""
    res = client.post("/api/patients/", headers=HEADERS, json={
        **VALID_MOTHER_PATIENT,
        "name": "High Risk Mother",
        "age": 17,
        "health_notes": "diabetes, hypertension",
    })
    assert res.status_code == 200
    assert res.json()["risk_level"] == "high"


def test_create_adult_patient():
    res = client.post("/api/patients/", headers=HEADERS, json={
        "type": "adult", "name": "Adult Patient", "age": 45, "gender": "male",
    })
    assert res.status_code == 200
    assert res.json()["type"] == "adult"


def test_list_patients():
    res = client.get("/api/patients/", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    assert len(res.json()) > 0


def test_list_patients_filter_by_type():
    res = client.get("/api/patients/?type=child", headers=HEADERS)
    assert res.status_code == 200
    for p in res.json():
        assert p["type"] == "child"


def test_list_patients_pagination():
    res = client.get("/api/patients/?limit=2&offset=0", headers=HEADERS)
    assert res.status_code == 200
    assert len(res.json()) <= 2


def test_get_patient_by_id():
    create = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD_PATIENT)
    pid = create.json()["id"]
    res = client.get(f"/api/patients/{pid}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["id"] == pid


def test_get_nonexistent_patient():
    res = client.get("/api/patients/99999", headers=HEADERS)
    assert res.status_code == 404


def test_update_patient():
    create = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD_PATIENT)
    pid = create.json()["id"]
    updated = {**VALID_CHILD_PATIENT, "name": "Updated Child", "weight": 11.0}
    res = client.put(f"/api/patients/{pid}", headers=HEADERS, json=updated)
    assert res.status_code == 200
    assert res.json()["name"] == "Updated Child"


def test_update_nonexistent_patient():
    res = client.put("/api/patients/99999", headers=HEADERS, json=VALID_CHILD_PATIENT)
    assert res.status_code == 404


def test_delete_patient():
    create = client.post("/api/patients/", headers=HEADERS, json={
        **VALID_CHILD_PATIENT, "name": "To Delete"
    })
    pid = create.json()["id"]
    res = client.delete(f"/api/patients/{pid}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"
    # Verify gone
    get = client.get(f"/api/patients/{pid}", headers=HEADERS)
    assert get.status_code == 404


def test_delete_nonexistent_patient():
    res = client.delete("/api/patients/99999", headers=HEADERS)
    assert res.status_code == 404


def test_assess_growth():
    res = client.post("/api/patients/assess-growth", headers=HEADERS, json={
        "age_months": 12, "weight": 9.5, "height": 74.0, "gender": "male",
    })
    assert res.status_code == 200
    assert "classification" in res.json()


def test_patient_stats():
    res = client.get("/api/patients/stats/summary", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "total" in body
    assert "by_type" in body


def test_patient_alerts():
    res = client.get("/api/patients/alerts/all", headers=HEADERS)
    assert res.status_code == 200
    assert "alerts" in res.json()
    assert "count" in res.json()


def test_create_prescription():
    create = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD_PATIENT)
    pid = create.json()["id"]
    res = client.post(f"/api/patients/{pid}/prescriptions", headers=HEADERS, json={
        "patient_id": pid,
        "draft_json": '{"medications": [{"name": "Paracetamol", "dosage": "500mg"}]}',
    })
    assert res.status_code == 200
    body = res.json()
    assert body["patient_id"] == pid
    assert body["id"] > 0


def test_create_prescription_invalid_json():
    create = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD_PATIENT)
    pid = create.json()["id"]
    res = client.post(f"/api/patients/{pid}/prescriptions", headers=HEADERS, json={
        "patient_id": pid,
        "draft_json": "not valid json {{{",
    })
    assert res.status_code == 422


def test_create_prescription_nonexistent_patient():
    res = client.post("/api/patients/99999/prescriptions", headers=HEADERS, json={
        "patient_id": 99999,
        "draft_json": '{"medications": []}',
    })
    assert res.status_code == 404


def test_list_prescriptions():
    create = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD_PATIENT)
    pid = create.json()["id"]
    client.post(f"/api/patients/{pid}/prescriptions", headers=HEADERS, json={
        "patient_id": pid,
        "draft_json": '{"medications": []}',
    })
    res = client.get(f"/api/patients/{pid}/prescriptions", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    assert len(res.json()) >= 1


def test_verify_prescription():
    create_p = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD_PATIENT)
    pid = create_p.json()["id"]
    create_rx = client.post(f"/api/patients/{pid}/prescriptions", headers=HEADERS, json={
        "patient_id": pid,
        "draft_json": '{"medications": []}',
    })
    assert create_rx.status_code == 200, f"Prescription create failed: {create_rx.json()}"
    rx_id = create_rx.json()["id"]
    res = client.put(f"/api/patients/prescriptions/{rx_id}/verify", headers=HEADERS, json={
        "doctor_name": "Dr. Smith",
        "doctor_registration": "REG12345",
    })
    assert res.status_code == 200
    body = res.json()
    assert body["verified"] == 1
    assert body["doctor_name"] == "Dr. Smith"


def test_verify_nonexistent_prescription():
    res = client.put("/api/patients/prescriptions/99999/verify", headers=HEADERS, json={
        "doctor_name": "Dr. X", "doctor_registration": "REGX",
    })
    assert res.status_code == 404


def test_upload_patient_media_and_list_it():
    create = client.post("/api/patients/", headers=HEADERS, json=VALID_CHILD_PATIENT)
    pid = create.json()["id"]

    mock_vision = {
        "success": True,
        "analysis": {
            "document_type": "Prescription",
            "readable_text": "Rx text",
            "summary": "Prescription extracted.",
            "confidence": "High",
        },
    }

    with patch("routers.patients.analyze_image_with_vision", return_value=mock_vision):
        res = client.post(
            f"/api/patients/{pid}/media",
            headers=HEADERS,
            files={"file": ("rx.jpg", MINIMAL_JPEG, "image/jpeg")},
            data={"media_kind": "prescription", "source_type": "camera"},
        )

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["patient_id"] == pid
    assert body["media_kind"] == "prescription"
    assert body["source_type"] == "camera"
    assert body["review_status"] == "not_required"

    listed = client.get(f"/api/patients/{pid}/media", headers=HEADERS)
    assert listed.status_code == 200
    assert any(item["id"] == body["id"] for item in listed.json())


def test_upload_xray_media_requires_doctor_review():
    create = client.post("/api/patients/", headers=HEADERS, json=VALID_MOTHER_PATIENT)
    pid = create.json()["id"]

    res = client.post(
        f"/api/patients/{pid}/media",
        headers=HEADERS,
        files={"file": ("xray.jpg", MINIMAL_JPEG, "image/jpeg")},
        data={"media_kind": "xray", "worker_note": "Chest pain follow-up"},
    )

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["review_status"] == "pending_review"
    assert body["requires_review"] is True
    assert "doctor review" in (body.get("ai_analysis") or "").lower()


def test_review_patient_media_marks_reviewed():
    create = client.post("/api/patients/", headers=HEADERS, json=VALID_MOTHER_PATIENT)
    pid = create.json()["id"]

    upload = client.post(
        f"/api/patients/{pid}/media",
        headers=HEADERS,
        files={"file": ("ultrasound.jpg", MINIMAL_JPEG, "image/jpeg")},
        data={"media_kind": "ultrasound"},
    )
    assert upload.status_code == 200, upload.text
    media_id = upload.json()["id"]

    res = client.put(
        f"/api/patients/media/{media_id}/review",
        headers=HEADERS,
        json={
            "doctor_name": "Dr. Honest",
            "doctor_registration": "REG-9090",
            "doctor_notes": "Reviewed and referred for radiology consultation.",
        },
    )

    assert res.status_code == 200, res.text
    body = res.json()
    analysis = json.loads(body["ai_analysis"])
    assert body["review_status"] == "reviewed"
    assert body["doctor_name"] == "Dr. Honest"
    assert body["requires_review"] is False
    assert body["review_reasons"] == []
    assert analysis["_review"]["status"] == "reviewed"
    assert analysis["_doctor_review"]["doctor_name"] == "Dr. Honest"


def test_review_patient_media_rejects_non_patient_documents():
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO documents (filename, file_type, category, stored_path, review_status)
            VALUES (?, ?, ?, ?, ?)""",
            ("standalone.png", "image/png", "health_record", "tmp/standalone.png", "not_required"),
        )
        doc_id = cursor.lastrowid

    res = client.put(
        f"/api/patients/media/{doc_id}/review",
        headers=HEADERS,
        json={
            "doctor_name": "Dr. Honest",
            "doctor_registration": "REG-9090",
            "doctor_notes": "Should not apply.",
        },
    )

    assert res.status_code == 404

    with get_db() as conn:
        row = conn.execute("SELECT review_status, doctor_name FROM documents WHERE id = ?", (doc_id,)).fetchone()

    assert row["review_status"] == "not_required"
    assert row["doctor_name"] is None
