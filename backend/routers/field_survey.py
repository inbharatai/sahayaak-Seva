from fastapi import APIRouter, HTTPException, Query
from models import FieldSurveyCreate, FieldSurveyResponse
from database import get_db
from utils.audit import log_action
from utils.api_response import paginated

router = APIRouter(prefix="/api/field-survey", tags=["Field Survey"])


@router.get("/")
def list_field_surveys(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    response_format: str = Query(
        default="list",
        pattern="^(list|page)$",
        alias="format",
        description="Response format: list (default) or page",
    ),
):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM field_survey_responses ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) AS cnt FROM field_survey_responses").fetchone()["cnt"]
        items = [dict(r) for r in rows]
        if response_format == "page":
            return paginated(items, total, limit, offset)
        return items


@router.post("/", response_model=FieldSurveyResponse, status_code=201)
def create_field_survey(data: FieldSurveyCreate):
    with get_db() as conn:
        # Check for duplicate response_id
        existing = conn.execute(
            "SELECT id FROM field_survey_responses WHERE response_id = ?",
            (data.response_id,),
        ).fetchone()
        if existing:
            raise HTTPException(409, f"Response ID '{data.response_id}' already exists")

        cursor = conn.execute(
            """INSERT INTO field_survey_responses
            (response_id, date_time, rha_email, rha_name, branch_name, geo_location,
             village_name, household_number, patient_name, patient_gender, patient_age,
             patient_mobile_number, present_absent, under_treatment, aware_of_rhcf,
             patient_illness, eye_test, bp_reading, sugar_test, proposed_visit_date, transcript)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data.response_id, data.date_time, data.rha_email, data.rha_name,
                data.branch_name, data.geo_location, data.village_name,
                data.household_number, data.patient_name, data.patient_gender,
                data.patient_age, data.patient_mobile_number, data.present_absent,
                data.under_treatment, data.aware_of_rhcf, data.patient_illness,
                data.eye_test, data.bp_reading, data.sugar_test,
                data.proposed_visit_date, data.transcript,
            ),
        )
        row_id = cursor.lastrowid

    log_action("create_field_survey", "field_survey", entity_id=row_id,
               details=f"response_id={data.response_id}, patient={data.patient_name}")

    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM field_survey_responses WHERE id = ?", (row_id,)
        ).fetchone()
        return dict(row)


@router.get("/{response_id}", response_model=FieldSurveyResponse)
def get_field_survey(response_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM field_survey_responses WHERE response_id = ?",
            (response_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Field survey response not found")
        return dict(row)


@router.delete("/{response_id}")
def delete_field_survey(response_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT id FROM field_survey_responses WHERE response_id = ?",
            (response_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Field survey response not found")
        conn.execute(
            "DELETE FROM field_survey_responses WHERE response_id = ?",
            (response_id,),
        )

    log_action("delete_field_survey", "field_survey",
               entity_id=row["id"], details=f"response_id={response_id}")
    return {"status": "deleted", "response_id": response_id}
