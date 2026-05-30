"""FHIR export endpoints backed by Sahaayak Seva's existing relational model.

These endpoints provide a practical FHIR starting point and intentionally keep
mappings conservative and transparent.
"""
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from database import get_db

router = APIRouter(prefix="/api/fhir", tags=["FHIR Export"])


def _bundle(resources: list[dict[str, Any]], total: int, count: int, offset: int) -> dict[str, Any]:
    return {
        "resourceType": "Bundle",
        "type": "searchset",
        "total": total,
        "entry": [{"resource": r} for r in resources],
        "meta": {
            "count": count,
            "offset": offset,
        },
    }


def _map_gender(gender: str | None) -> str:
    g = (gender or "").strip().lower()
    if g in ("male", "m"):
        return "male"
    if g in ("female", "f"):
        return "female"
    if g in ("other", "non-binary", "nonbinary"):
        return "other"
    return "unknown"


def _approx_birth_date(age: int | None, age_months: int | None) -> str | None:
    today = date.today()
    if age_months is not None:
        return (today - timedelta(days=int(age_months) * 30)).isoformat()
    if age is not None:
        try:
            return date(today.year - int(age), 1, 1).isoformat()
        except Exception:
            return None
    return None


def _patient_resource(row: dict[str, Any]) -> dict[str, Any]:
    telecom = []
    if row.get("phone"):
        telecom.append({"system": "phone", "value": row["phone"], "use": "mobile"})
    if row.get("guardian_phone"):
        telecom.append({"system": "phone", "value": row["guardian_phone"], "use": "home"})

    extensions = [
        {"url": "urn:rhcf-seva:patient-type", "valueString": row.get("type", "adult")},
    ]
    if row.get("risk_level"):
        extensions.append({"url": "urn:rhcf-seva:risk-level", "valueString": row["risk_level"]})
    if row.get("classification"):
        extensions.append({"url": "urn:rhcf-seva:growth-classification", "valueString": row["classification"]})

    resource = {
        "resourceType": "Patient",
        "id": str(row["id"]),
        "identifier": [{"system": "urn:rhcf-seva:patient-id", "value": str(row["id"])}],
        "name": [{"use": "official", "text": row.get("name") or "Unknown"}],
        "gender": _map_gender(row.get("gender")),
        "extension": extensions,
    }

    birth_date = _approx_birth_date(row.get("age"), row.get("age_months"))
    if birth_date:
        resource["birthDate"] = birth_date
    if telecom:
        resource["telecom"] = telecom
    if row.get("address"):
        resource["address"] = [{"text": row["address"]}]

    return resource


def _observations_for_patient(row: dict[str, Any]) -> list[dict[str, Any]]:
    observations: list[dict[str, Any]] = []
    patient_ref = {"reference": f"Patient/{row['id']}", "display": row.get("name") or "Patient"}
    effective = row.get("updated_at") or row.get("created_at")

    if row.get("weight") is not None:
        observations.append(
            {
                "resourceType": "Observation",
                "id": f"weight-{row['id']}",
                "status": "final",
                "category": [{"text": "vital-signs"}],
                "code": {
                    "coding": [{"system": "http://loinc.org", "code": "29463-7", "display": "Body weight"}],
                    "text": "Body weight",
                },
                "subject": patient_ref,
                "effectiveDateTime": effective,
                "valueQuantity": {
                    "value": row["weight"],
                    "unit": "kg",
                    "system": "http://unitsofmeasure.org",
                    "code": "kg",
                },
            }
        )

    if row.get("height") is not None:
        observations.append(
            {
                "resourceType": "Observation",
                "id": f"height-{row['id']}",
                "status": "final",
                "category": [{"text": "vital-signs"}],
                "code": {
                    "coding": [{"system": "http://loinc.org", "code": "8302-2", "display": "Body height"}],
                    "text": "Body height",
                },
                "subject": patient_ref,
                "effectiveDateTime": effective,
                "valueQuantity": {
                    "value": row["height"],
                    "unit": "cm",
                    "system": "http://unitsofmeasure.org",
                    "code": "cm",
                },
            }
        )

    if row.get("classification"):
        observations.append(
            {
                "resourceType": "Observation",
                "id": f"growth-{row['id']}",
                "status": "final",
                "code": {"text": "Growth classification"},
                "subject": patient_ref,
                "effectiveDateTime": effective,
                "valueCodeableConcept": {"text": row["classification"]},
            }
        )

    if row.get("type") == "mother" and row.get("risk_level"):
        observations.append(
            {
                "resourceType": "Observation",
                "id": f"maternal-risk-{row['id']}",
                "status": "final",
                "code": {"text": "Maternal risk level"},
                "subject": patient_ref,
                "effectiveDateTime": effective,
                "valueCodeableConcept": {"text": row["risk_level"]},
            }
        )

    return observations


def _diagnostic_report_from_document(row: dict[str, Any]) -> dict[str, Any]:
    status = "final" if row.get("review_status") == "reviewed" else "preliminary"
    resource: dict[str, Any] = {
        "resourceType": "DiagnosticReport",
        "id": f"doc-{row['id']}",
        "status": status,
        "code": {
            "text": row.get("media_kind") or row.get("category") or "clinical-document",
        },
        "issued": row.get("reviewed_at") or row.get("created_at"),
        "effectiveDateTime": row.get("created_at"),
        "presentedForm": [
            {
                "contentType": row.get("file_type") or "application/octet-stream",
                "title": row.get("filename") or "document",
                "url": row.get("stored_path") or "",
            }
        ],
    }

    patient_id = row.get("patient_id")
    if patient_id:
        resource["subject"] = {
            "reference": f"Patient/{patient_id}",
            "display": row.get("patient_name") or f"Patient {patient_id}",
        }

    if row.get("ai_analysis"):
        resource["conclusion"] = str(row["ai_analysis"])[:5000]
    elif row.get("extracted_text"):
        resource["conclusion"] = str(row["extracted_text"])[:5000]

    if row.get("doctor_name"):
        resource["performer"] = [{"display": row["doctor_name"]}]

    return resource


def _diagnostic_report_from_report(row: dict[str, Any]) -> dict[str, Any]:
    resource: dict[str, Any] = {
        "resourceType": "DiagnosticReport",
        "id": f"report-{row['id']}",
        "status": "final",
        "code": {
            "text": row.get("report_type") or row.get("title") or "program-report",
        },
        "effectiveDateTime": row.get("report_date"),
        "issued": row.get("created_at"),
    }

    if row.get("title"):
        resource["conclusion"] = row["title"]
    if row.get("content"):
        summary = str(row["content"])[:5000]
        resource["presentedForm"] = [{"contentType": "text/plain", "title": row.get("title") or "report", "data": summary}]

    return resource


@router.get("/Patient")
def export_patients(
    patient_type: str | None = Query(default=None, alias="type", max_length=20),
    count: int = Query(default=100, ge=1, le=500, alias="_count"),
    offset: int = Query(default=0, ge=0, alias="_offset"),
):
    with get_db() as conn:
        if patient_type:
            rows = conn.execute(
                "SELECT * FROM patients WHERE type = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (patient_type, count, offset),
            ).fetchall()
            total = conn.execute(
                "SELECT COUNT(*) AS cnt FROM patients WHERE type = ?",
                (patient_type,),
            ).fetchone()["cnt"]
        else:
            rows = conn.execute(
                "SELECT * FROM patients ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (count, offset),
            ).fetchall()
            total = conn.execute("SELECT COUNT(*) AS cnt FROM patients").fetchone()["cnt"]

    resources = [_patient_resource(dict(r)) for r in rows]
    return _bundle(resources, total, count, offset)


@router.get("/Patient/{patient_id}")
def export_patient(patient_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Patient not found")
    return _patient_resource(dict(row))


@router.get("/Observation")
def export_observations(
    patient_id: int | None = Query(default=None),
    count: int = Query(default=100, ge=1, le=500, alias="_count"),
    offset: int = Query(default=0, ge=0, alias="_offset"),
):
    with get_db() as conn:
        if patient_id is not None:
            rows = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM patients ORDER BY created_at DESC").fetchall()

    all_resources: list[dict[str, Any]] = []
    for row in rows:
        all_resources.extend(_observations_for_patient(dict(row)))

    total = len(all_resources)
    resources = all_resources[offset: offset + count]
    return _bundle(resources, total, count, offset)


@router.get("/DiagnosticReport")
def export_diagnostic_reports(
    patient_id: int | None = Query(default=None),
    include_aggregate_reports: bool = Query(default=True),
    count: int = Query(default=100, ge=1, le=500, alias="_count"),
    offset: int = Query(default=0, ge=0, alias="_offset"),
):
    resources: list[dict[str, Any]] = []

    with get_db() as conn:
        if patient_id is not None:
            doc_rows = conn.execute(
                """SELECT d.*, p.name AS patient_name
                FROM documents d
                LEFT JOIN patients p ON p.id = d.patient_id
                WHERE d.patient_id = ?
                ORDER BY d.created_at DESC""",
                (patient_id,),
            ).fetchall()
        else:
            doc_rows = conn.execute(
                """SELECT d.*, p.name AS patient_name
                FROM documents d
                LEFT JOIN patients p ON p.id = d.patient_id
                ORDER BY d.created_at DESC"""
            ).fetchall()

        for row in doc_rows:
            resources.append(_diagnostic_report_from_document(dict(row)))

        if include_aggregate_reports and patient_id is None:
            report_rows = conn.execute(
                "SELECT * FROM reports ORDER BY report_date DESC, id DESC"
            ).fetchall()
            for row in report_rows:
                resources.append(_diagnostic_report_from_report(dict(row)))

    total = len(resources)
    paged = resources[offset: offset + count]
    return _bundle(paged, total, count, offset)

