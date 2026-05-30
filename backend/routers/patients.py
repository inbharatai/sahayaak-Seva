"""Unified patients (beneficiaries) router — replaces separate children + mothers modules.

Supports patient types: child, mother, adult, elderly.
Includes: CRUD, growth assessment, risk assessment, visual screening, patient media vault, prescriptions.
"""
import json
import os
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Query
from models import (
    PatientCreate, PatientResponse, GrowthInput,
    PrescriptionCreate, PrescriptionVerify, PrescriptionResponse,
    DocumentResponse, DocumentReviewUpdate,
)
from database import get_db
from utils.growth import classify_growth
from utils.audit import log_action
from utils.api_response import paginated
from utils.ai import visual_health_screening
from routers.ocr import (
    UPLOAD_DIR,
    _safe_filename,
    _detect_mime_from_bytes,
    _extract_pdf_text,
    _extract_pdf_first_page_as_image,
    _analyze_pdf_text_with_ai,
    build_document_response,
    analyze_image_with_vision,
)

router = APIRouter(prefix="/api/patients", tags=["Patients"])

PATIENT_MEDIA_DIR = os.path.join(UPLOAD_DIR, "patient_media")
os.makedirs(PATIENT_MEDIA_DIR, exist_ok=True)

_VIDEO_MIME_EXTENSIONS: dict[str, tuple[str, ...]] = {
    "video/mp4": (".mp4", ".m4v"),
    "video/quicktime": (".mov", ".qt"),
    "video/webm": (".webm",),
}

_MEDIA_KIND_TO_CATEGORY = {
    "document": "general",
    "prescription": "prescription",
    "lab_report": "lab_report",
    "xray": "health_record",
    "ultrasound": "health_record",
    "general_image": "health_record",
    "video": "general",
}


# ── CRUD ─────────────────────────────────────────────────────────────────────

@router.get("/")
def list_patients(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    type: str | None = Query(None, max_length=20, description="Filter by type: child, mother, adult, elderly"),
    response_format: str = Query(
        default="list",
        pattern="^(list|page)$",
        alias="format",
        description="Response format: list (default) or page",
    ),
):
    with get_db() as conn:
        if type:
            rows = conn.execute(
                "SELECT * FROM patients WHERE type = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (type, limit, offset),
            ).fetchall()
            total = conn.execute("SELECT COUNT(*) AS cnt FROM patients WHERE type = ?", (type,)).fetchone()["cnt"]
        else:
            rows = conn.execute(
                "SELECT * FROM patients ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
            total = conn.execute("SELECT COUNT(*) AS cnt FROM patients").fetchone()["cnt"]
        items = [dict(r) for r in rows]
        if response_format == "page":
            return paginated(items, total, limit, offset)
        return items


@router.post("/", response_model=PatientResponse)
def create_patient(patient: PatientCreate):
    classification = None
    risk_level = patient.risk_level or "normal"
    today = date.today()
    today_str = str(today)

    # Type-specific logic
    if patient.type == "child":
        if patient.age_months is None or patient.weight is None or patient.height is None:
            raise HTTPException(status_code=422, detail="Child requires age_months, weight, and height")
        growth = classify_growth(patient.age_months, patient.weight, patient.height)
        classification = growth["classification"]

    if patient.type == "mother":
        risk_level = _assess_mother_risk(patient)

    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO patients
            (type, name, age, age_months, gender, phone, address, guardian_name, guardian_phone,
             weight, height, classification, due_date, last_visit, risk_level, num_children, health_notes, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                patient.type, patient.name, patient.age, patient.age_months,
                patient.gender, patient.phone, patient.address,
                patient.guardian_name, patient.guardian_phone,
                patient.weight, patient.height, classification,
                str(patient.due_date) if patient.due_date else None,
                today_str if patient.type == "mother" else (str(patient.last_visit) if patient.last_visit else None),
                risk_level, patient.num_children,
                patient.health_notes, patient.notes,
            ),
        )
        patient_id = cursor.lastrowid

        # Auto-create registration visit — set the appropriate FK so visit history is linked
        _reg_mother_id = patient_id if patient.type == "mother" else None
        _reg_child_id = patient_id if patient.type == "child" else None
        conn.execute(
            "INSERT INTO visits (visit_type, mother_id, child_id, visit_date, notes, worker_name) VALUES (?, ?, ?, ?, ?, ?)",
            ("registration", _reg_mother_id, _reg_child_id, today_str, f"Patient registered: {patient.name} ({patient.type})", ""),
        )

        # Type-specific reminders
        if patient.type == "child":
            followup_due = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
            conn.execute(
                "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                (f"Follow-up: {patient.name}", f"Follow-up visit for {patient.name} (child, {classification})", followup_due, "visit"),
            )
            if classification in ("severe_underweight", "moderate_underweight"):
                urgent_due = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
                conn.execute(
                    "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                    (f"URGENT nutrition: {patient.name}", f"{patient.name} classified as {classification}. Schedule nutritional counseling.", urgent_due, "checkup"),
                )

        elif patient.type == "mother":
            followup_due = (datetime.now(timezone.utc) + timedelta(days=14)).isoformat()
            conn.execute(
                "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                (f"Follow-up: {patient.name}", f"Scheduled follow-up for {patient.name} (mother, risk: {risk_level})", followup_due, "visit"),
            )
            if risk_level == "high":
                urgent_due = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
                conn.execute(
                    "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                    (f"URGENT high-risk: {patient.name}", f"High-risk pregnancy for {patient.name}. Arrange ANM/doctor visit.", urgent_due, "checkup"),
                )
            if patient.due_date:
                due_d = patient.due_date if isinstance(patient.due_date, date) else date.fromisoformat(str(patient.due_date))
                days_until = (due_d - today).days
                if days_until > 14:
                    pre_delivery = (datetime.now(timezone.utc) + timedelta(days=max(days_until - 14, 1))).isoformat()
                    conn.execute(
                        "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                        (f"Pre-delivery: {patient.name}", f"{patient.name} due on {patient.due_date}. Ensure hospital readiness.", pre_delivery, "checkup"),
                    )

        else:
            # adult/elderly: standard 30-day follow-up
            followup_due = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
            conn.execute(
                "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                (f"Follow-up: {patient.name}", f"Routine follow-up for {patient.name} ({patient.type})", followup_due, "visit"),
            )

        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()

    details = f"{patient.name} ({patient.type})"
    if classification:
        details += f" - {classification}"
    if risk_level != "normal":
        details += f" - risk:{risk_level}"
    log_action("create_patient", "patient", entity_id=patient_id, details=details)
    return dict(row)


@router.get("/stats/summary")
def patient_stats():
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) as cnt FROM patients").fetchone()["cnt"]
        by_type = conn.execute(
            "SELECT type, COUNT(*) as cnt FROM patients GROUP BY type"
        ).fetchall()
        children_severe = conn.execute(
            "SELECT COUNT(*) as cnt FROM patients WHERE type='child' AND classification='severe_underweight'"
        ).fetchone()["cnt"]
        mothers_high_risk = conn.execute(
            "SELECT COUNT(*) as cnt FROM patients WHERE type='mother' AND risk_level='high'"
        ).fetchone()["cnt"]
        today = str(date.today())
        near_due = conn.execute(
            "SELECT COUNT(*) as cnt FROM patients WHERE type='mother' AND due_date BETWEEN ? AND ?",
            (today, str(date.today() + timedelta(days=30))),
        ).fetchone()["cnt"]

        return {
            "total": total,
            "by_type": {r["type"]: r["cnt"] for r in by_type},
            "children_severe_underweight": children_severe,
            "mothers_high_risk": mothers_high_risk,
            "mothers_near_delivery_30d": near_due,
        }


@router.get("/alerts/all")
def patient_alerts():
    """Alerts across all patient types: high risk, missed checkups, near delivery."""
    today = date.today()
    alerts = []

    with get_db() as conn:
        # High risk mothers
        high_risk = conn.execute("SELECT * FROM patients WHERE type='mother' AND risk_level='high'").fetchall()
        for m in high_risk:
            alerts.append({
                "type": "high_risk", "severity": "critical", "patient_id": m["id"],
                "patient_name": m["name"], "patient_type": "mother",
                "message": f"High risk pregnancy: {m['name']}. Notes: {m['health_notes'] or 'N/A'}",
            })

        # Near delivery
        near_due = conn.execute(
            "SELECT * FROM patients WHERE type='mother' AND due_date IS NOT NULL AND due_date BETWEEN ? AND ?",
            (str(today), str(today + timedelta(days=30))),
        ).fetchall()
        for m in near_due:
            days_left = (date.fromisoformat(m["due_date"]) - today).days
            alerts.append({
                "type": "near_delivery", "severity": "warning", "patient_id": m["id"],
                "patient_name": m["name"], "patient_type": "mother",
                "message": f"{m['name']} due in {days_left} days ({m['due_date']})",
            })

        # Severe underweight children
        severe = conn.execute("SELECT * FROM patients WHERE type='child' AND classification='severe_underweight'").fetchall()
        for c in severe:
            alerts.append({
                "type": "severe_underweight", "severity": "critical", "patient_id": c["id"],
                "patient_name": c["name"], "patient_type": "child",
                "message": f"{c['name']} is severely underweight. Immediate nutrition intervention needed.",
            })

    return {"alerts": alerts, "count": len(alerts)}


@router.get("/{patient_id}/media", response_model=list[DocumentResponse])
def list_patient_media(patient_id: int):
    with get_db() as conn:
        patient = conn.execute("SELECT id, type FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")

        conditions = ["patient_id = ?"]
        params: list[int] = [patient_id]
        patient_type = str(patient["type"] or "")
        if patient_type == "child":
            conditions.append("related_child_id = ?")
            params.append(patient_id)
        if patient_type == "mother":
            conditions.append("related_mother_id = ?")
            params.append(patient_id)

        rows = conn.execute(
            f"SELECT * FROM documents WHERE {' OR '.join(conditions)} ORDER BY created_at DESC",
            tuple(params),
        ).fetchall()
        return [build_document_response(dict(row)) for row in rows]


@router.post("/{patient_id}/media", response_model=DocumentResponse)
async def upload_patient_media(
    patient_id: int,
    file: UploadFile = File(...),
    media_kind: str = Form(default="document"),
    source_type: str = Form(default="upload"),
    visit_id: int | None = Form(default=None),
    worker_note: str = Form(default=""),
):
    with get_db() as conn:
        patient = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        if visit_id is not None:
            visit = conn.execute("SELECT id FROM visits WHERE id = ?", (visit_id,)).fetchone()
            if not visit:
                raise HTTPException(status_code=404, detail="Visit not found")
        patient_data = dict(patient)

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large. Max 20MB")

    safe_name = _safe_filename(file.filename or "patient-media")
    media_kind_normalized = (media_kind or "document").strip().lower().replace(" ", "_")
    category = _MEDIA_KIND_TO_CATEGORY.get(media_kind_normalized, "general")
    effective_mime = _resolve_media_mime(file.filename or safe_name, file.content_type, content)
    is_pdf = effective_mime == "application/pdf"
    is_video = effective_mime.startswith("video/")
    requires_doctor_review = media_kind_normalized in {"xray", "ultrasound"} or is_video
    review_status = "pending_review" if requires_doctor_review else "not_required"

    stored_filename = f"patient_{patient_id}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{safe_name}"
    stored_path = os.path.join(PATIENT_MEDIA_DIR, stored_filename)
    with open(stored_path, "wb") as output:
        output.write(content)

    ai_analysis_json: str | None = None
    extracted_text = ""
    try:
        if is_pdf:
            extracted_text = _extract_pdf_text(content).strip()
            if extracted_text:
                ai_analysis_json = _analyze_pdf_text_with_ai(extracted_text, category)
            else:
                page_image = _extract_pdf_first_page_as_image(content)
                if page_image and not requires_doctor_review:
                    vision_result = analyze_image_with_vision(page_image, "image/jpeg", category)
                    ai_analysis_json, extracted_text = _vision_payload_to_json(vision_result)
        elif effective_mime.startswith("image/") and not requires_doctor_review:
            vision_result = analyze_image_with_vision(content, effective_mime, category)
            ai_analysis_json, extracted_text = _vision_payload_to_json(vision_result)

        if requires_doctor_review:
            ai_analysis_json = _doctor_review_pending_analysis(media_kind_normalized, worker_note, ai_analysis_json)

        with get_db() as conn:
            related_mother_id = patient_id if patient_data.get("type") == "mother" else None
            related_child_id = patient_id if patient_data.get("type") == "child" else None
            cursor = conn.execute(
                """INSERT INTO documents (
                filename, file_type, extracted_text, ai_analysis, category, stored_path,
                patient_id, visit_id, media_kind, source_type, review_status,
                related_mother_id, related_child_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    safe_name,
                    effective_mime,
                    extracted_text or None,
                    ai_analysis_json,
                    category,
                    stored_path,
                    patient_id,
                    visit_id,
                    media_kind_normalized,
                    (source_type or "upload").strip().lower() or "upload",
                    review_status,
                    related_mother_id,
                    related_child_id,
                ),
            )
            media_id = cursor.lastrowid
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (media_id,)).fetchone()
    except Exception:
        try:
            os.remove(stored_path)
        except OSError:
            pass
        raise

    log_action("upload_patient_media", "document", entity_id=media_id, details=f"patient={patient_id}, kind={media_kind_normalized}")
    return build_document_response(dict(row))


@router.put("/media/{media_id}/review", response_model=DocumentResponse)
def review_patient_media(media_id: int, review: DocumentReviewUpdate):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (media_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Media not found")
        if row["patient_id"] is None and row["related_child_id"] is None and row["related_mother_id"] is None:
            raise HTTPException(status_code=404, detail="Media not found")

        ai_analysis_json = row["ai_analysis"]
        try:
            parsed = json.loads(ai_analysis_json) if ai_analysis_json else {}
        except (TypeError, ValueError, json.JSONDecodeError):
            parsed = {}
        reviewed_at = datetime.now(timezone.utc).isoformat()
        parsed["_doctor_review"] = {
            "doctor_name": review.doctor_name,
            "doctor_registration": review.doctor_registration,
            "doctor_notes": review.doctor_notes or "",
            "reviewed_at": reviewed_at,
        }
        parsed["_review"] = {
            "status": "reviewed",
            "edited_fields": ["doctor_name", "doctor_registration", "doctor_notes"],
            "reviewed_at": reviewed_at,
        }

        conn.execute(
            """UPDATE documents
            SET review_status = ?, doctor_name = ?, doctor_registration = ?, doctor_notes = ?, reviewed_at = ?, ai_analysis = ?
            WHERE id = ?""",
            (
                "reviewed",
                review.doctor_name,
                review.doctor_registration,
                review.doctor_notes,
                reviewed_at,
                json.dumps(parsed, ensure_ascii=False),
                media_id,
            ),
        )
        updated_row = conn.execute("SELECT * FROM documents WHERE id = ?", (media_id,)).fetchone()

    log_action("review_patient_media", "document", entity_id=media_id, details=f"doctor={review.doctor_name}")
    return build_document_response(dict(updated_row))


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(patient_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Patient not found")
        return dict(row)


@router.put("/{patient_id}", response_model=PatientResponse)
def update_patient(patient_id: int, patient: PatientCreate):
    classification = None
    risk_level = patient.risk_level or "normal"

    if patient.type == "child" and patient.age_months is not None and patient.weight and patient.height:
        growth = classify_growth(patient.age_months, patient.weight, patient.height)
        classification = growth["classification"]
    if patient.type == "mother":
        risk_level = _assess_mother_risk(patient)

    with get_db() as conn:
        existing = conn.execute("SELECT id FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Patient not found")

        conn.execute(
            """UPDATE patients SET type=?, name=?, age=?, age_months=?, gender=?, phone=?, address=?,
            guardian_name=?, guardian_phone=?, weight=?, height=?, classification=?,
            due_date=?, last_visit=?, risk_level=?, num_children=?, health_notes=?, notes=?,
            updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            (
                patient.type, patient.name, patient.age, patient.age_months, patient.gender,
                patient.phone, patient.address, patient.guardian_name, patient.guardian_phone,
                patient.weight, patient.height, classification,
                str(patient.due_date) if patient.due_date else None,
                str(patient.last_visit) if patient.last_visit else None,
                risk_level, patient.num_children, patient.health_notes, patient.notes, patient_id,
            ),
        )
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()

    log_action("update_patient", "patient", entity_id=patient_id)
    return dict(row)


@router.delete("/{patient_id}")
def delete_patient(patient_id: int):
    with get_db() as conn:
        existing = conn.execute("SELECT id, name FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Patient not found")
        patient_name = existing["name"]
        # Delete reminders created for this patient (exact title patterns used at creation / visual screening)
        for _title in (
            f"Follow-up: {patient_name}",
            f"URGENT nutrition: {patient_name}",
            f"URGENT high-risk: {patient_name}",
            f"Pre-delivery: {patient_name}",
            f"URGENT follow-up: {patient_name}",
        ):
            conn.execute("DELETE FROM reminders WHERE title = ? AND is_completed = 0", (_title,))
        # Unlink visits (FK is ON DELETE SET NULL, but explicit cleanup avoids orphaned nulls)
        conn.execute("UPDATE visits SET mother_id = NULL WHERE mother_id = ?", (patient_id,))
        conn.execute("UPDATE visits SET child_id = NULL WHERE child_id = ?", (patient_id,))
        conn.execute("DELETE FROM prescriptions WHERE patient_id = ?", (patient_id,))
        conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    log_action("delete_patient", "patient", entity_id=patient_id)
    return {"status": "deleted"}


# ── Growth Assessment ────────────────────────────────────────────────────────

@router.post("/assess-growth")
def assess_growth(data: GrowthInput):
    result = classify_growth(data.age_months, data.weight, data.height)
    log_action("assess_growth", "patient", details=f"age={data.age_months}m, weight={data.weight}kg")
    return result


# ── Visual Screening ─────────────────────────────────────────────────────────

@router.post("/{patient_id}/visual-screening")
async def visual_screen_patient(
    patient_id: int,
    file: UploadFile = File(...),
    worker_note: str = Form(default=""),
    ui_locale: str = Form(default="en"),
):
    """Run AI visual screening on any patient type (non-diagnostic)."""
    with get_db() as conn:
        patient = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        patient_data = dict(patient)

    content_type = file.content_type or "image/jpeg"
    if content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="Video upload is supported via frontend frame extraction. Please retry from app.")

    media = await file.read()
    if not media:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(media) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large. Max 8MB")

    ptype = patient_data.get("type", "adult")
    context_parts = [f"name={patient_data.get('name')}", f"type={ptype}"]
    if ptype == "child":
        context_parts += [
            f"age_months={patient_data.get('age_months')}", f"weight={patient_data.get('weight')}",
            f"height={patient_data.get('height')}", f"classification={patient_data.get('classification')}",
        ]
    elif ptype == "mother":
        context_parts += [
            f"age={patient_data.get('age')}", f"risk_level={patient_data.get('risk_level')}",
            f"due_date={patient_data.get('due_date')}", f"health_notes={patient_data.get('health_notes')}",
        ]
    else:
        context_parts += [
            f"age={patient_data.get('age')}", f"health_notes={patient_data.get('health_notes')}",
        ]
    if worker_note:
        context_parts.append(f"note={worker_note[:300]}")
    context = ", ".join(context_parts)

    # Use ptype as screening_type: child or mother have specific prompts, others use general "patient"
    screening_type = ptype if ptype in ("child", "mother") else "patient"
    result = visual_health_screening(media, content_type, screening_type, context, output_language=ui_locale)
    if not result.get("success"):
        msg = result.get("error") or "AI visual screening failed"
        status = 400 if "Only image files" in msg else 503
        raise HTTPException(status_code=status, detail=msg)

    analysis = result.get("analysis") or {}
    risk = analysis.get("risk_level", "unknown")
    summary = analysis.get("summary") or result.get("raw") or "No summary generated"

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    screening_note = f"[AI Screening {timestamp}] Risk: {risk}. {summary}"

    with get_db() as conn:
        # Append screening to notes/health_notes
        existing_notes = patient_data.get("health_notes") or patient_data.get("notes") or ""
        merged = f"{existing_notes}\n\n{screening_note}".strip()
        note_col = "health_notes" if ptype in ("mother", "adult", "elderly") else "notes"
        conn.execute(
            f"UPDATE patients SET {note_col} = ?, updated_at=CURRENT_TIMESTAMP WHERE id = ?",
            (merged, patient_id),
        )

        # Save as global note
        conn.execute(
            "INSERT INTO notes (title, content, category, tags) VALUES (?, ?, ?, ?)",
            (f"Screening: {patient_data.get('name')}", screening_note, "health", f"ai_screening,patient_{patient_id}"),
        )

        # High-risk reminder
        if str(risk).lower() == "high":
            reminder_title = f"URGENT follow-up: {patient_data.get('name')}"
            existing_reminder = conn.execute(
                "SELECT id FROM reminders WHERE title = ? AND is_completed = 0 LIMIT 1", (reminder_title,),
            ).fetchone()
            if not existing_reminder:
                due = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
                conn.execute(
                    "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                    (reminder_title, f"High-risk AI screening flagged for {patient_data.get('name')}.", due, "checkup"),
                )

    log_action("visual_screen_patient", "patient", entity_id=patient_id, details=f"type={ptype}, risk={risk}")
    return {
        "patient_id": patient_id,
        "filename": file.filename,
        "content_type": content_type,
        "result": analysis or {"raw": result.get("raw")},
    }


# ── Prescriptions ────────────────────────────────────────────────────────────

@router.post("/{patient_id}/prescriptions", response_model=PrescriptionResponse)
def create_prescription(patient_id: int, rx: PrescriptionCreate):
    # Validate JSON
    try:
        json.loads(rx.draft_json)
    except (json.JSONDecodeError, TypeError):
        raise HTTPException(status_code=422, detail="draft_json must be valid JSON")
    if rx.screening_json:
        try:
            json.loads(rx.screening_json)
        except (json.JSONDecodeError, TypeError):
            raise HTTPException(status_code=422, detail="screening_json must be valid JSON")

    with get_db() as conn:
        patient = conn.execute("SELECT id, name FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")

        cursor = conn.execute(
            "INSERT INTO prescriptions (patient_id, draft_json, screening_json) VALUES (?, ?, ?)",
            (patient_id, rx.draft_json, rx.screening_json),
        )
        rx_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM prescriptions WHERE id = ?", (rx_id,)).fetchone()

    log_action("create_prescription", "prescription", entity_id=rx_id, details=f"patient={patient['name']}")
    return dict(row)


@router.get("/{patient_id}/prescriptions", response_model=list[PrescriptionResponse])
def list_prescriptions(patient_id: int):
    with get_db() as conn:
        patient = conn.execute("SELECT id FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        rows = conn.execute(
            "SELECT * FROM prescriptions WHERE patient_id = ? ORDER BY created_at DESC", (patient_id,),
        ).fetchall()
        return [dict(r) for r in rows]


@router.get("/prescriptions/{rx_id}", response_model=PrescriptionResponse)
def get_prescription(rx_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM prescriptions WHERE id = ?", (rx_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Prescription not found")
        return dict(row)


@router.put("/prescriptions/{rx_id}/verify", response_model=PrescriptionResponse)
def verify_prescription(rx_id: int, body: PrescriptionVerify):
    """Mark prescription as verified & approved by doctor."""
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM prescriptions WHERE id = ?", (rx_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Prescription not found")

        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "UPDATE prescriptions SET verified = 1, doctor_name = ?, doctor_registration = ?, verified_at = ? WHERE id = ?",
            (body.doctor_name, body.doctor_registration, now, rx_id),
        )
        row = conn.execute("SELECT * FROM prescriptions WHERE id = ?", (rx_id,)).fetchone()

    log_action("verify_prescription", "prescription", entity_id=rx_id, details=f"doctor={body.doctor_name}")
    return dict(row)


# ── Internal helpers ─────────────────────────────────────────────────────────

def _resolve_media_mime(filename: str, claimed_mime: str | None, content: bytes) -> str:
    detected = _detect_mime_from_bytes(content)
    if detected:
        return detected

    claimed = (claimed_mime or "").lower().strip()
    if claimed in _VIDEO_MIME_EXTENSIONS:
        return claimed

    lowered = filename.lower()
    for mime, suffixes in _VIDEO_MIME_EXTENSIONS.items():
        if lowered.endswith(suffixes):
            return mime

    raise HTTPException(
        status_code=400,
        detail="Unsupported media type. Please upload an image, PDF, MP4, MOV, or WebM file.",
    )


def _vision_payload_to_json(vision_result: dict | None) -> tuple[str | None, str]:
    if not isinstance(vision_result, dict):
        return None, ""
    if vision_result.get("success") and isinstance(vision_result.get("analysis"), dict):
        analysis = vision_result["analysis"]
        raw_text = analysis.get("readable_text", "") or ""
        return json.dumps(analysis, ensure_ascii=False), str(raw_text).strip()
    raw = vision_result.get("raw")
    if raw:
        cleaned = str(raw).strip()
        return json.dumps({"raw_text": cleaned}, ensure_ascii=False), cleaned
    return None, ""


def _doctor_review_pending_analysis(media_kind: str, worker_note: str, existing_json: str | None) -> str:
    summary = (
        "Stored for doctor review. AI does not provide a final diagnosis for this media type."
        if media_kind in {"xray", "ultrasound"}
        else "Stored successfully. Review the uploaded video manually or run AI visual screening on a representative frame."
    )
    disclaimer = (
        "AI-assisted support only. X-ray and ultrasound always require doctor or radiologist review."
        if media_kind in {"xray", "ultrasound"}
        else "AI-assisted support only. Uploaded videos are stored without automated diagnosis."
    )
    payload = {
        "summary": summary,
        "disclaimer": disclaimer,
        "doctor_referral_recommended": True,
        "worker_note": worker_note[:500] if worker_note else "",
    }
    if existing_json:
        try:
            parsed = json.loads(existing_json)
            if isinstance(parsed, dict):
                parsed.update(payload)
                return json.dumps(parsed, ensure_ascii=False)
        except (TypeError, ValueError, json.JSONDecodeError):
            pass
    return json.dumps(payload, ensure_ascii=False)

def _assess_mother_risk(patient: PatientCreate) -> str:
    risk_factors = 0
    if patient.age and (patient.age <= 18 or patient.age >= 35):
        risk_factors += 1
    if patient.health_notes:
        high_risk_keywords = [
            "diabetes", "hypertension", "bp", "bleeding", "anemia",
            "hiv", "hepatitis", "preeclampsia", "eclampsia", "placenta",
            "twins", "multiple", "previous cesarean", "c-section",
        ]
        notes_lower = patient.health_notes.lower()
        for keyword in high_risk_keywords:
            if keyword in notes_lower:
                risk_factors += 1
    if patient.num_children and patient.num_children >= 4:
        risk_factors += 1
    if risk_factors >= 2:
        return "high"
    elif risk_factors == 1:
        return "moderate"
    return "normal"
