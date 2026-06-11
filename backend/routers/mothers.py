from datetime import date, timedelta, datetime, timezone
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi import Query
from models import MotherCreate, MotherUpdate, MotherResponse
from database import get_db
from utils.audit import log_action
from utils.api_response import paginated
from utils.ai import visual_health_screening

router = APIRouter(prefix="/api/mothers", tags=["Mothers"])


@router.get("/")
def list_mothers(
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
            "SELECT * FROM mothers ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) AS cnt FROM mothers").fetchone()["cnt"]
        items = [dict(r) for r in rows]
        if response_format == "page":
            return paginated(items, total, limit, offset)
        return items


@router.post("/", response_model=MotherResponse)
def create_mother(mother: MotherCreate):
    risk = _assess_risk(mother)
    today = date.today()
    today_str = str(today)

    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO mothers (name, age, phone, address, due_date, last_visit, health_notes, risk_level, num_children)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (mother.name, mother.age, mother.phone, mother.address,
             str(mother.due_date) if mother.due_date else None,
             today_str,  # Set last_visit to today on registration
             mother.health_notes, risk, mother.num_children)
        )
        mother_id = cursor.lastrowid

        # Auto-create registration visit
        # NOTE: visits.mother_id FK references patients(id), not mothers(id).
        # We deliberately omit mother_id here to avoid FK constraint violations
        # since mothers use their own autoincrement table separate from patients.
        try:
            conn.execute(
                "INSERT INTO visits (visit_type, visit_date, notes, worker_name) VALUES (?, ?, ?, ?)",
                ("registration", today_str, f"Mother registered: {mother.name}, risk: {risk}", ""),
            )
        except Exception:
            pass  # visit creation is best-effort

        # Auto-create follow-up reminder (14 days)
        followup_due = (datetime.now(timezone.utc) + timedelta(days=14)).isoformat()
        conn.execute(
            "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
            (
                f"Follow-up visit: {mother.name}",
                f"Scheduled follow-up for {mother.name} (risk: {risk}). Check vitals and maternal health.",
                followup_due,
                "visit",
            ),
        )

        # High-risk: urgent follow-up in 3 days
        if risk == "high":
            urgent_due = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
            conn.execute(
                "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                (
                    f"URGENT high-risk follow-up: {mother.name}",
                    f"{mother.name} assessed as high-risk. Arrange ANM/doctor visit. Health: {mother.health_notes or 'N/A'}",
                    urgent_due,
                    "checkup",
                ),
            )

        # Pre-delivery reminder if due_date is set
        if mother.due_date:
            due_d = mother.due_date if isinstance(mother.due_date, date) else date.fromisoformat(str(mother.due_date))
            days_until = (due_d - today).days
            if days_until > 14:
                # Reminder 14 days before due date
                pre_delivery = (datetime.now(timezone.utc) + timedelta(days=max(days_until - 14, 1))).isoformat()
                conn.execute(
                    "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                    (
                        f"Pre-delivery preparation: {mother.name}",
                        f"{mother.name} is due on {mother.due_date}. Ensure hospital bag, transport, and birth plan ready.",
                        pre_delivery,
                        "checkup",
                    ),
                )

        row = conn.execute("SELECT * FROM mothers WHERE id = ?", (mother_id,)).fetchone()

    log_action("create_mother", "mother", entity_id=mother_id, details=f"{mother.name} - risk: {risk}")
    return dict(row)


@router.get("/{mother_id}", response_model=MotherResponse)
def get_mother(mother_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM mothers WHERE id = ?", (mother_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Mother not found")
        return dict(row)


@router.put("/{mother_id}", response_model=MotherResponse)
def update_mother(mother_id: int, mother: MotherUpdate):
    """Partial update — only fields that are sent will be changed."""
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM mothers WHERE id = ?", (mother_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Mother not found")

        # Merge: keep existing values for fields not provided
        current = dict(existing)
        updates = mother.model_dump(exclude_none=True)
        if not updates:
            # Nothing to update — return current record
            return current

        # Build SET clause dynamically from provided fields
        set_parts = []
        values = []
        field_map = {
            "name": "name", "age": "age", "phone": "phone", "address": "address",
            "due_date": "due_date", "last_visit": "last_visit",
            "health_notes": "health_notes", "num_children": "num_children",
        }
        for py_field, db_col in field_map.items():
            if py_field in updates:
                set_parts.append(f"{db_col} = ?")
                val = updates[py_field]
                # Convert date objects to strings for DB storage
                if isinstance(val, date):
                    val = str(val)
                values.append(val)

        # Recompute risk_level if relevant fields changed
        merged = {**current, **updates}
        risk = _assess_risk_from_fields(
            name=merged.get("name", ""),
            health_notes=merged.get("health_notes"),
            risk_level=merged.get("risk_level", "normal"),
            due_date=merged.get("due_date"),
            num_children=merged.get("num_children", 0),
        )
        set_parts.append("risk_level = ?")
        values.append(risk)
        set_parts.append("updated_at = CURRENT_TIMESTAMP")
        values.append(mother_id)

        sql = f"UPDATE mothers SET {', '.join(set_parts)} WHERE id = ?"
        conn.execute(sql, values)
        row = conn.execute("SELECT * FROM mothers WHERE id = ?", (mother_id,)).fetchone()

    log_action("update_mother", "mother", entity_id=mother_id)
    return dict(row)


@router.delete("/{mother_id}")
def delete_mother(mother_id: int):
    with get_db() as conn:
        existing = conn.execute("SELECT id, name FROM mothers WHERE id = ?", (mother_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Mother not found")
        mother_name = existing["name"]
        # Delete dependent records to avoid FK constraint failures
        conn.execute("DELETE FROM visits WHERE mother_id = ?", (mother_id,))
        # Delete reminders created for this mother (matched by the exact title patterns used at creation)
        for pattern in (
            f"Follow-up visit: {mother_name}",
            f"URGENT high-risk follow-up: {mother_name}",
            f"Pre-delivery preparation: {mother_name}",
            f"URGENT follow-up: {mother_name}",
        ):
            conn.execute(
                "DELETE FROM reminders WHERE title = ? AND is_completed = 0",
                (pattern,),
            )
        conn.execute("DELETE FROM mothers WHERE id = ?", (mother_id,))
    log_action("delete_mother", "mother", entity_id=mother_id)
    return {"status": "deleted"}


@router.get("/alerts/all")
def get_alerts():
    """Get alerts for high risk, missed checkups, and near delivery."""
    today = date.today()
    alerts = []

    with get_db() as conn:
        # High risk pregnancies
        high_risk = conn.execute(
            "SELECT * FROM mothers WHERE risk_level = 'high'"
        ).fetchall()
        for m in high_risk:
            alerts.append({
                "type": "high_risk",
                "severity": "critical",
                "mother_id": m["id"],
                "mother_name": m["name"],
                "message": f"High risk pregnancy: {m['name']}. Health notes: {m['health_notes'] or 'N/A'}"
            })

        # Near delivery (due within 30 days)
        near_due = conn.execute(
            "SELECT * FROM mothers WHERE due_date IS NOT NULL AND due_date BETWEEN ? AND ?",
            (str(today), str(today + timedelta(days=30)))
        ).fetchall()
        for m in near_due:
            due = m["due_date"]
            # due_date may be stored as a full ISO datetime or a plain date
            try:
                due_date_val = datetime.fromisoformat(due).date() if "T" in str(due) else date.fromisoformat(str(due))
            except (ValueError, TypeError):
                due_date_val = date.fromisoformat(str(due)[:10])
            days_left = (due_date_val - today).days
            alerts.append({
                "type": "near_delivery",
                "severity": "warning",
                "mother_id": m["id"],
                "mother_name": m["name"],
                "message": f"{m['name']} is due in {days_left} days ({m['due_date']})"
            })

        # Missed checkups (last visit > 30 days ago)
        all_mothers = conn.execute("SELECT * FROM mothers WHERE last_visit IS NOT NULL").fetchall()
        for m in all_mothers:
            last_visit_raw = m["last_visit"]
            # last_visit may be stored as a full ISO datetime or a plain date
            try:
                last = datetime.fromisoformat(str(last_visit_raw)).date() if "T" in str(last_visit_raw) else date.fromisoformat(str(last_visit_raw))
            except (ValueError, TypeError):
                last = date.fromisoformat(str(last_visit_raw)[:10])
            if (today - last).days > 30:
                alerts.append({
                    "type": "missed_checkup",
                    "severity": "warning",
                    "mother_id": m["id"],
                    "mother_name": m["name"],
                    "message": f"{m['name']} has not visited in {(today - last).days} days (last: {m['last_visit']})"
                })

    return {"alerts": alerts, "count": len(alerts)}


@router.get("/stats/summary")
def mothers_stats():
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) as cnt FROM mothers").fetchone()["cnt"]
        high_risk = conn.execute("SELECT COUNT(*) as cnt FROM mothers WHERE risk_level = 'high'").fetchone()["cnt"]
        today = str(date.today())
        near_due = conn.execute(
            "SELECT COUNT(*) as cnt FROM mothers WHERE due_date BETWEEN ? AND ?",
            (today, str(date.today() + timedelta(days=30)))
        ).fetchone()["cnt"]

        return {"total": total, "high_risk": high_risk, "near_delivery_30d": near_due}


def _assess_risk(mother: MotherCreate) -> str:
    """Assess pregnancy risk level based on available data."""
    return _assess_risk_from_fields(
        name=mother.name,
        health_notes=mother.health_notes,
        risk_level=mother.risk_level or "normal",
        due_date=mother.due_date,
        num_children=mother.num_children or 0,
        age=mother.age,
    )


def _assess_risk_from_fields(
    name: str = "",
    health_notes: str | None = None,
    risk_level: str = "normal",
    due_date=None,
    num_children: int = 0,
    age: int | None = None,
) -> str:
    """Assess pregnancy risk level from individual fields (supports partial updates)."""
    risk_factors = 0

    if age and (age <= 18 or age >= 35):
        risk_factors += 1

    if health_notes:
        high_risk_keywords = [
            "diabetes", "hypertension", "bp", "bleeding", "anemia",
            "hiv", "hepatitis", "preeclampsia", "eclampsia", "placenta",
            "twins", "multiple", "previous cesarean", "c-section"
        ]
        notes_lower = health_notes.lower()
        for keyword in high_risk_keywords:
            if keyword in notes_lower:
                risk_factors += 1

    if num_children and num_children >= 4:
        risk_factors += 1

    if risk_factors >= 2:
        return "high"
    elif risk_factors == 1:
        return "moderate"
    return risk_level if risk_level in ("high", "moderate", "critical") else "normal"


@router.post("/{mother_id}/visual-screening")
async def visual_screen_mother(
    mother_id: int,
    file: UploadFile = File(...),
    worker_note: str = Form(default=""),
    ui_locale: str = Form(default="en"),
):
    """Run AI visual screening on a mother image (non-diagnostic)."""
    with get_db() as conn:
        mother = conn.execute("SELECT * FROM mothers WHERE id = ?", (mother_id,)).fetchone()
        if not mother:
            raise HTTPException(status_code=404, detail="Mother not found")
        mother_data = dict(mother)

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
        f"name={mother_data.get('name')}, age={mother_data.get('age')}, risk_level={mother_data.get('risk_level')}, "
        f"due_date={mother_data.get('due_date')}, health_notes={mother_data.get('health_notes')}, note={worker_note[:300]}"
    )
    result = visual_health_screening(media, content_type, "mother", context, output_language=ui_locale)
    if not result.get("success"):
        msg = result.get("error") or "AI visual screening failed"
        status = 400 if "Only image files" in msg else 503
        raise HTTPException(status_code=status, detail=msg)

    analysis = result.get("analysis") or {}
    risk = analysis.get("risk_level", "unknown")
    summary = analysis.get("summary") or result.get("raw") or "No summary generated"

    # Save screening output under mother record and global notes.
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    screening_note = f"[AI Screening {timestamp}] Risk: {risk}. {summary}"
    with get_db() as conn:
        existing_health_notes = mother_data.get("health_notes") or ""
        merged_notes = f"{existing_health_notes}\n\n{screening_note}".strip()
        conn.execute(
            "UPDATE mothers SET health_notes = ?, updated_at=CURRENT_TIMESTAMP WHERE id = ?",
            (merged_notes, mother_id),
        )
        conn.execute(
            "INSERT INTO notes (title, content, category, tags) VALUES (?, ?, ?, ?)",
            (
                f"Mother Screening: {mother_data.get('name')}",
                screening_note,
                "health",
                f"ai_screening,mother_{mother_id}",
            ),
        )

        # Generate follow-up reminder for high-risk findings (deduplicated by title if pending).
        if str(risk).lower() == "high":
            reminder_title = f"URGENT follow-up: {mother_data.get('name')}"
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
                        f"High-risk AI screening flagged for mother {mother_data.get('name')}. Arrange ANM/doctor review.",
                        due,
                        "checkup",
                    ),
                )

    log_action("visual_screen_mother", "mother", entity_id=mother_id, details=f"risk={risk}")
    return {
        "mother_id": mother_id,
        "filename": file.filename,
        "content_type": content_type,
        "result": analysis or {"raw": result.get("raw")},
    }
