"""Patient Encounters router — field visit / encounter records linked to patients.

Replaces the standalone field_survey_responses workflow. Each encounter is
tied to a patient via patient_id, giving longitudinal visit history.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, Literal
from database import get_db
from models import PatientEncounterCreate, PatientEncounterResponse

router = APIRouter(prefix="/api/patients", tags=["Patient Encounters"])


# ── Convenience: create patient + encounter in one call ────────────────────
# NOTE: This MUST be registered before /{patient_id} routes so FastAPI
# doesn't try to match "create-with-encounter" as a patient_id.


class PatientWithEncounterCreate(BaseModel):
    """Create a new patient with their first encounter in a single request."""
    # Patient fields
    type: str = "adult"
    name: str = Field(..., min_length=1, max_length=200)
    age: Optional[int] = Field(None, ge=0, le=150)
    age_months: Optional[int] = Field(None, ge=0, le=72)
    gender: Optional[str] = "unknown"
    phone: Optional[str] = Field(None, max_length=15)
    address: Optional[str] = Field(None, max_length=500)
    guardian_name: Optional[str] = Field(None, max_length=200)
    guardian_phone: Optional[str] = Field(None, max_length=15)
    weight: Optional[float] = Field(None, gt=0, le=500)
    height: Optional[float] = Field(None, gt=0, le=300)
    risk_level: Optional[str] = "normal"
    health_notes: Optional[str] = Field(None, max_length=5000)
    notes: Optional[str] = Field(None, max_length=2000)
    # Encounter fields
    worker_name: Optional[str] = Field(None, max_length=200)
    worker_email: Optional[str] = Field(None, max_length=200)
    branch_name: Optional[str] = Field(None, max_length=200)
    geo_location: Optional[str] = Field(None, max_length=100)
    village_name: Optional[str] = Field(None, max_length=200)
    household_number: Optional[str] = Field(None, max_length=50)
    present_absent: Optional[Literal["Present", "Absent"]] = None
    under_treatment: Optional[Literal["RHCF", "Others", "No"]] = None
    aware_of_rhcf: Optional[Literal["Y", "N"]] = None
    patient_illness: Optional[str] = Field(None, max_length=2000)
    eye_test: Optional[Literal["Y", "N"]] = None
    bp_reading: Optional[str] = Field(None, max_length=20)
    sugar_test: Optional[str] = Field(None, max_length=20)
    proposed_visit_date: Optional[str] = Field(None, max_length=20)
    transcript: Optional[str] = Field(None, max_length=50000)


@router.post("/create-with-encounter", status_code=201)
def create_patient_with_encounter(payload: PatientWithEncounterCreate):
    """Create a new patient and their first encounter in one call.

    This is the primary endpoint for the voice-fill field form workflow:
    the worker records patient info + visit data in one go.
    """
    with get_db() as conn:
        # 1. Create the patient
        ptype = payload.type or "adult"
        cur = conn.execute(
            """INSERT INTO patients
               (type, name, age, age_months, gender, phone, address,
                guardian_name, guardian_phone, weight, height,
                risk_level, health_notes, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                ptype, payload.name, payload.age, payload.age_months,
                payload.gender, payload.phone, payload.address,
                payload.guardian_name, payload.guardian_phone,
                payload.weight, payload.height,
                payload.risk_level, payload.health_notes, payload.notes,
            ),
        )
        patient_id = cur.lastrowid

        # 2. Create the encounter
        conn.execute(
            """INSERT INTO patient_encounters
               (patient_id, worker_name, worker_email, branch_name, geo_location,
                village_name, household_number, present_absent, under_treatment,
                aware_of_rhcf, patient_illness, eye_test, bp_reading, sugar_test,
                proposed_visit_date, transcript, source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                patient_id,
                payload.worker_name,
                payload.worker_email,
                payload.branch_name,
                payload.geo_location,
                payload.village_name,
                payload.household_number,
                payload.present_absent,
                payload.under_treatment,
                payload.aware_of_rhcf,
                payload.patient_illness,
                payload.eye_test,
                payload.bp_reading,
                payload.sugar_test,
                payload.proposed_visit_date,
                payload.transcript,
                "field_visit",
            ),
        )

        # 3. Return both patient and encounter data
        patient_row = dict(conn.execute(
            "SELECT * FROM patients WHERE id = ?", (patient_id,)
        ).fetchone())
        encounters = [
            dict(r) for r in conn.execute(
                "SELECT * FROM patient_encounters WHERE patient_id = ? ORDER BY created_at DESC",
                (patient_id,),
            ).fetchall()
        ]

        return {"patient": patient_row, "encounters": encounters}


# ── Per-patient encounter CRUD ────────────────────────────────────────────


@router.get("/{patient_id}/encounters", response_model=list[PatientEncounterResponse])
def list_encounters(
    patient_id: int,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List all encounters for a patient, newest first."""
    with get_db() as conn:
        # Verify patient exists
        patient = conn.execute(
            "SELECT id FROM patients WHERE id = ?", (patient_id,)
        ).fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")

        rows = conn.execute(
            """SELECT * FROM patient_encounters
               WHERE patient_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?""",
            (patient_id, limit, offset),
        ).fetchall()
        return [dict(r) for r in rows]


@router.post("/{patient_id}/encounters", response_model=PatientEncounterResponse, status_code=201)
def create_encounter(patient_id: int, encounter: PatientEncounterCreate):
    """Create a new encounter for a patient."""
    with get_db() as conn:
        # Verify patient exists
        patient = conn.execute(
            "SELECT id FROM patients WHERE id = ?", (patient_id,)
        ).fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")

        # Ensure patient_id in payload matches path
        encounter.patient_id = patient_id

        cur = conn.execute(
            """INSERT INTO patient_encounters
               (patient_id, worker_name, worker_email, branch_name, geo_location,
                village_name, household_number, present_absent, under_treatment,
                aware_of_rhcf, patient_illness, eye_test, bp_reading, sugar_test,
                proposed_visit_date, transcript, source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                patient_id,
                encounter.worker_name,
                encounter.worker_email,
                encounter.branch_name,
                encounter.geo_location,
                encounter.village_name,
                encounter.household_number,
                encounter.present_absent,
                encounter.under_treatment,
                encounter.aware_of_rhcf,
                encounter.patient_illness,
                encounter.eye_test,
                encounter.bp_reading,
                encounter.sugar_test,
                encounter.proposed_visit_date,
                encounter.transcript,
                encounter.source,
            ),
        )
        encounter_id = cur.lastrowid

        row = conn.execute(
            "SELECT * FROM patient_encounters WHERE id = ?", (encounter_id,)
        ).fetchone()
        return dict(row)


@router.get("/{patient_id}/encounters/{encounter_id}", response_model=PatientEncounterResponse)
def get_encounter(patient_id: int, encounter_id: int):
    """Get a specific encounter."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM patient_encounters WHERE id = ? AND patient_id = ?",
            (encounter_id, patient_id),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Encounter not found")
        return dict(row)


@router.put("/{patient_id}/encounters/{encounter_id}", response_model=PatientEncounterResponse)
def update_encounter(patient_id: int, encounter_id: int, encounter: PatientEncounterCreate):
    """Update an encounter record."""
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM patient_encounters WHERE id = ? AND patient_id = ?",
            (encounter_id, patient_id),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Encounter not found")

        conn.execute(
            """UPDATE patient_encounters SET
               worker_name = ?, worker_email = ?, branch_name = ?,
               geo_location = ?, village_name = ?, household_number = ?,
               present_absent = ?, under_treatment = ?, aware_of_rhcf = ?,
               patient_illness = ?, eye_test = ?, bp_reading = ?,
               sugar_test = ?, proposed_visit_date = ?, transcript = ?,
               source = ?
               WHERE id = ? AND patient_id = ?""",
            (
                encounter.worker_name,
                encounter.worker_email,
                encounter.branch_name,
                encounter.geo_location,
                encounter.village_name,
                encounter.household_number,
                encounter.present_absent,
                encounter.under_treatment,
                encounter.aware_of_rhcf,
                encounter.patient_illness,
                encounter.eye_test,
                encounter.bp_reading,
                encounter.sugar_test,
                encounter.proposed_visit_date,
                encounter.transcript,
                encounter.source,
                encounter_id,
                patient_id,
            ),
        )

        row = conn.execute(
            "SELECT * FROM patient_encounters WHERE id = ?", (encounter_id,)
        ).fetchone()
        return dict(row)


@router.delete("/{patient_id}/encounters/{encounter_id}", status_code=204)
def delete_encounter(patient_id: int, encounter_id: int):
    """Delete an encounter record."""
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM patient_encounters WHERE id = ? AND patient_id = ?",
            (encounter_id, patient_id),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Encounter not found")
        conn.execute(
            "DELETE FROM patient_encounters WHERE id = ? AND patient_id = ?",
            (encounter_id, patient_id),
        )