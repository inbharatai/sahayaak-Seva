from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi import Query
from models import ChildCreate, ChildUpdate, ChildResponse, GrowthInput
from database import get_db
from utils.growth import classify_growth
from utils.audit import log_action
from utils.api_response import paginated
from utils.ai import visual_health_screening

router = APIRouter(prefix="/api/children", tags=["Children"])


@router.get("/")
def list_children(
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
            "SELECT * FROM children ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) AS cnt FROM children").fetchone()["cnt"]
        items = [dict(r) for r in rows]
        if response_format == "page":
            return paginated(items, total, limit, offset)
        return items


@router.post("/", response_model=ChildResponse)
def create_child(child: ChildCreate):
    growth = classify_growth(child.age_months, child.weight, child.height)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO children (name, age_months, weight, height, gender, guardian_name, guardian_phone, classification, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (child.name, child.age_months, child.weight, child.height, child.gender,
             child.guardian_name, child.guardian_phone, growth["classification"], child.notes)
        )
        child_id = cursor.lastrowid

        # Auto-create registration visit
        # NOTE: visits.child_id FK references patients(id), not children(id).
        # We deliberately omit child_id here to avoid FK constraint violations
        # since children use their own autoincrement table separate from patients.
        try:
            conn.execute(
                "INSERT INTO visits (visit_type, visit_date, notes, worker_name) VALUES (?, ?, ?, ?)",
                ("registration", today, f"Child registered: {child.name}, {growth['classification']}", ""),
            )
        except Exception:
            pass  # visit creation is best-effort

        # Auto-create follow-up reminder (7 days from now)
        followup_due = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
        conn.execute(
            "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
            (
                f"Follow-up: {child.name}",
                f"Follow-up visit for {child.name} (age: {child.age_months}m, growth: {growth['classification']}). Check weight and nutrition.",
                followup_due,
                "visit",
            ),
        )

        # If severe/moderate underweight, add urgent checkup reminder
        if growth["classification"] in ("severe_underweight", "moderate_underweight"):
            urgent_due = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
            conn.execute(
                "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                (
                    f"URGENT nutrition checkup: {child.name}",
                    f"{child.name} classified as {growth['classification']}. Schedule nutritional counseling with caregiver.",
                    urgent_due,
                    "checkup",
                ),
            )

        row = conn.execute("SELECT * FROM children WHERE id = ?", (child_id,)).fetchone()

    log_action("create_child", "child", entity_id=child_id, details=f"{child.name} - {growth['classification']}")
    return dict(row)


@router.get("/{child_id}", response_model=ChildResponse)
def get_child(child_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM children WHERE id = ?", (child_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Child not found")
        return dict(row)


@router.put("/{child_id}", response_model=ChildResponse)
def update_child(child_id: int, child: ChildUpdate):
    """Partial update — only fields that are sent will be changed."""
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM children WHERE id = ?", (child_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Child not found")

        # Merge: keep existing values for fields not provided
        current = dict(existing)
        updates = child.model_dump(exclude_none=True)
        if not updates:
            # Nothing to update — return current record
            return current

        # Build SET clause dynamically from provided fields
        set_parts = []
        values = []
        field_map = {
            "name": "name", "age_months": "age_months", "weight": "weight",
            "height": "height", "gender": "gender", "guardian_name": "guardian_name",
            "guardian_phone": "guardian_phone", "notes": "notes",
        }
        for py_field, db_col in field_map.items():
            if py_field in updates:
                set_parts.append(f"{db_col} = ?")
                values.append(updates[py_field])

        # Recompute classification if weight/height/age_months changed
        age_m = updates.get("age_months", current["age_months"])
        w = updates.get("weight", current["weight"])
        h = updates.get("height", current["height"])
        growth = classify_growth(age_m, w, h)
        set_parts.append("classification = ?")
        values.append(growth["classification"])

        set_parts.append("updated_at = CURRENT_TIMESTAMP")
        values.append(child_id)

        sql = f"UPDATE children SET {', '.join(set_parts)} WHERE id = ?"
        conn.execute(sql, values)
        row = conn.execute("SELECT * FROM children WHERE id = ?", (child_id,)).fetchone()

    log_action("update_child", "child", entity_id=child_id)
    return dict(row)


@router.delete("/{child_id}")
def delete_child(child_id: int):
    with get_db() as conn:
        existing = conn.execute("SELECT id, name FROM children WHERE id = ?", (child_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Child not found")
        child_name = existing["name"]
        # Delete dependent records to avoid FK constraint failures
        conn.execute("DELETE FROM visits WHERE child_id = ?", (child_id,))
        # Delete reminders created for this child (matched by the exact title patterns used at creation)
        for pattern in (
            f"Follow-up: {child_name}",
            f"URGENT nutrition checkup: {child_name}",
            f"URGENT follow-up: {child_name}",
        ):
            conn.execute(
                "DELETE FROM reminders WHERE title = ? AND is_completed = 0",
                (pattern,),
            )
        conn.execute("DELETE FROM children WHERE id = ?", (child_id,))
    log_action("delete_child", "child", entity_id=child_id)
    return {"status": "deleted"}


@router.post("/assess-growth")
def assess_growth(data: GrowthInput):
    """Assess child growth without saving to database."""
    result = classify_growth(data.age_months, data.weight, data.height)
    log_action("assess_growth", "child", details=f"age={data.age_months}m, weight={data.weight}kg")
    return result


@router.get("/stats/summary")
def children_stats():
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) as cnt FROM children").fetchone()["cnt"]
        normal = conn.execute("SELECT COUNT(*) as cnt FROM children WHERE classification = 'normal'").fetchone()["cnt"]
        moderate = conn.execute("SELECT COUNT(*) as cnt FROM children WHERE classification = 'moderate_underweight'").fetchone()["cnt"]
        severe = conn.execute("SELECT COUNT(*) as cnt FROM children WHERE classification = 'severe_underweight'").fetchone()["cnt"]

        return {
            "total": total,
            "normal": normal,
            "moderate_underweight": moderate,
            "severe_underweight": severe
        }


@router.post("/{child_id}/visual-screening")
async def visual_screen_child(
    child_id: int,
    file: UploadFile = File(...),
    worker_note: str = Form(default=""),
    ui_locale: str = Form(default="en"),
):
    """Run AI visual screening on a child image (non-diagnostic)."""
    with get_db() as conn:
        child = conn.execute("SELECT * FROM children WHERE id = ?", (child_id,)).fetchone()
        if not child:
            raise HTTPException(status_code=404, detail="Child not found")
        child_data = dict(child)

    content_type = file.content_type or "image/jpeg"
    if content_type.startswith("video/"):
        raise HTTPException(
            status_code=400,
            detail="Video upload is supported via frontend frame extraction. Please retry from app.",
        )

    media = await file.read()
    if not media:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(media) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large. Max supported size is 8MB")

    context = (
        f"name={child_data.get('name')}, age_months={child_data.get('age_months')}, "
        f"weight={child_data.get('weight')}, height={child_data.get('height')}, "
        f"classification={child_data.get('classification')}, note={worker_note[:300]}"
    )
    result = visual_health_screening(media, content_type, "child", context, output_language=ui_locale)
    if not result.get("success"):
        msg = result.get("error") or "AI visual screening failed"
        status = 400 if "Only image files" in msg else 503
        raise HTTPException(status_code=status, detail=msg)

    analysis = result.get("analysis") or {}
    risk = analysis.get("risk_level", "unknown")
    summary = analysis.get("summary") or result.get("raw") or "No summary generated"

    # Save screening output under child record and global notes.
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    screening_note = f"[AI Screening {timestamp}] Risk: {risk}. {summary}"
    with get_db() as conn:
        existing_notes = child_data.get("notes") or ""
        merged_notes = f"{existing_notes}\n\n{screening_note}".strip()
        conn.execute(
            "UPDATE children SET notes = ?, updated_at=CURRENT_TIMESTAMP WHERE id = ?",
            (merged_notes, child_id),
        )
        conn.execute(
            "INSERT INTO notes (title, content, category, tags) VALUES (?, ?, ?, ?)",
            (
                f"Child Screening: {child_data.get('name')}",
                screening_note,
                "health",
                f"ai_screening,child_{child_id}",
            ),
        )

        # Generate follow-up reminder for high-risk findings (deduplicated by title if pending).
        if str(risk).lower() == "high":
            reminder_title = f"URGENT follow-up: {child_data.get('name')}"
            existing_reminder = conn.execute(
                "SELECT id FROM reminders WHERE title = ? AND is_completed = 0 LIMIT 1",
                (reminder_title,),
            ).fetchone()
            if not existing_reminder:
                due = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
                conn.execute(
                    "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                    (
                        reminder_title,
                        f"High-risk AI screening flagged for child {child_data.get('name')}. Arrange ANM/doctor review.",
                        due,
                        "checkup",
                    ),
                )

    log_action("visual_screen_child", "child", entity_id=child_id, details=f"risk={risk}")
    return {
        "child_id": child_id,
        "filename": file.filename,
        "content_type": content_type,
        "result": analysis or {"raw": result.get("raw")},
    }
