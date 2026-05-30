"""Tests for initial FHIR export endpoints."""
import os

from fastapi.testclient import TestClient

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from database import get_db
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


def test_fhir_patient_bundle_and_read():
    created = client.post(
        "/api/patients/",
        headers=HEADERS,
        json={"type": "adult", "name": "FHIR Patient", "age": 34, "gender": "male"},
    )
    assert created.status_code == 200
    patient_id = created.json()["id"]

    res = client.get("/api/fhir/Patient?_count=5&_offset=0", headers=HEADERS)
    assert res.status_code == 200
    bundle = res.json()
    assert bundle["resourceType"] == "Bundle"
    assert bundle["type"] == "searchset"
    assert isinstance(bundle["entry"], list)

    read_res = client.get(f"/api/fhir/Patient/{patient_id}", headers=HEADERS)
    assert read_res.status_code == 200
    resource = read_res.json()
    assert resource["resourceType"] == "Patient"
    assert resource["id"] == str(patient_id)


def test_fhir_observation_bundle_for_patient():
    created = client.post(
        "/api/patients/",
        headers=HEADERS,
        json={
            "type": "child",
            "name": "FHIR Child",
            "age_months": 24,
            "weight": 10.2,
            "height": 82.5,
            "gender": "female",
        },
    )
    assert created.status_code == 200
    patient_id = created.json()["id"]

    res = client.get(f"/api/fhir/Observation?patient_id={patient_id}&_count=20&_offset=0", headers=HEADERS)
    assert res.status_code == 200
    bundle = res.json()
    assert bundle["resourceType"] == "Bundle"
    entries = bundle.get("entry", [])
    assert len(entries) >= 1
    for entry in entries:
        resource = entry["resource"]
        assert resource["resourceType"] == "Observation"
        assert resource["subject"]["reference"] == f"Patient/{patient_id}"


def test_fhir_diagnostic_report_bundle_from_model_data():
    created = client.post(
        "/api/patients/",
        headers=HEADERS,
        json={"type": "adult", "name": "FHIR Report Patient", "age": 51, "gender": "female"},
    )
    assert created.status_code == 200
    patient_id = created.json()["id"]

    with get_db() as conn:
        conn.execute(
            """INSERT INTO documents (filename, file_type, extracted_text, ai_analysis, category, stored_path, patient_id, media_kind, source_type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                "fhir-doc.pdf",
                "application/pdf",
                "Extracted test text",
                "AI clinical summary",
                "lab_report",
                "/uploads/fhir-doc.pdf",
                patient_id,
                "lab_report",
                "upload",
            ),
        )

    report_create = client.post(
        "/api/reports/",
        headers=HEADERS,
        json={
            "report_type": "daily_summary",
            "title": "FHIR Export Report",
            "content": "Aggregate field summary",
            "report_date": "2026-05-30",
        },
    )
    assert report_create.status_code == 200

    patient_res = client.get(
        f"/api/fhir/DiagnosticReport?patient_id={patient_id}&_count=20&_offset=0",
        headers=HEADERS,
    )
    assert patient_res.status_code == 200
    patient_bundle = patient_res.json()
    patient_entries = patient_bundle.get("entry", [])
    assert len(patient_entries) >= 1
    assert all(e["resource"]["id"].startswith("doc-") for e in patient_entries)

    all_res = client.get("/api/fhir/DiagnosticReport?_count=500&_offset=0", headers=HEADERS)
    assert all_res.status_code == 200
    all_entries = all_res.json().get("entry", [])
    assert any(e["resource"]["id"].startswith("report-") for e in all_entries)
