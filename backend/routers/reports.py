from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi import Query
from pydantic import BaseModel, Field
from models import ReportCreate, ReportResponse, VisitCreate, VisitResponse
from database import get_db
from utils.audit import log_action

router = APIRouter(prefix="/api/reports", tags=["Reports"])


# --- Visits ---
@router.get("/visits", response_model=list[VisitResponse])
def list_visits(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM visits ORDER BY visit_date DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        return [dict(r) for r in rows]


@router.post("/visits", response_model=VisitResponse)
def create_visit(visit: VisitCreate):
    with get_db() as conn:
        if visit.mother_id is not None:
            mother_exists = conn.execute("SELECT 1 FROM mothers WHERE id = ?", (visit.mother_id,)).fetchone()
            if not mother_exists:
                raise HTTPException(status_code=400, detail=f"mother_id {visit.mother_id} does not exist")

        if visit.child_id is not None:
            child_exists = conn.execute("SELECT 1 FROM children WHERE id = ?", (visit.child_id,)).fetchone()
            if not child_exists:
                raise HTTPException(status_code=400, detail=f"child_id {visit.child_id} does not exist")

        cursor = conn.execute(
            "INSERT INTO visits (visit_type, mother_id, child_id, visit_date, notes, worker_name, location) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (visit.visit_type, visit.mother_id, visit.child_id, str(visit.visit_date), visit.notes, visit.worker_name, visit.location)
        )
        visit_id = cursor.lastrowid

        # Update mother's last_visit if applicable
        if visit.mother_id:
            conn.execute(
                "UPDATE mothers SET last_visit = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (str(visit.visit_date), visit.mother_id)
            )

        row = conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone()

    log_action("create_visit", "visit", entity_id=visit_id, details=visit.visit_type)
    return dict(row)


@router.delete("/visits/{visit_id}")
def delete_visit(visit_id: int):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM visits WHERE id = ?", (visit_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Visit not found")
        conn.execute("DELETE FROM visits WHERE id = ?", (visit_id,))
    log_action("delete_visit", "visit", entity_id=visit_id)
    return {"status": "deleted"}


# --- Schedule Visit (creates visit + reminder) ---

class ScheduleVisitRequest(BaseModel):
    visit_type: str = Field(..., min_length=1)
    mother_id: Optional[int] = None
    child_id: Optional[int] = None
    visit_date: str
    notes: Optional[str] = None
    worker_name: Optional[str] = None
    location: Optional[str] = None


@router.post("/schedule-visit")
def schedule_visit(req: ScheduleVisitRequest):
    """Create a visit AND auto-create a reminder for it."""
    with get_db() as conn:
        subject_name = ""
        if req.child_id:
            row = conn.execute("SELECT name FROM children WHERE id = ?", (req.child_id,)).fetchone()
            if not row:
                raise HTTPException(400, f"child_id {req.child_id} does not exist")
            subject_name = row["name"]
        if req.mother_id:
            row = conn.execute("SELECT name FROM mothers WHERE id = ?", (req.mother_id,)).fetchone()
            if not row:
                raise HTTPException(400, f"mother_id {req.mother_id} does not exist")
            subject_name = subject_name or row["name"]

        # Create the visit
        cursor = conn.execute(
            "INSERT INTO visits (visit_type, mother_id, child_id, visit_date, notes, worker_name, location) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (req.visit_type, req.mother_id, req.child_id, req.visit_date,
             req.notes, req.worker_name, req.location),
        )
        visit_id = cursor.lastrowid

        # Update mother's last_visit
        if req.mother_id:
            conn.execute(
                "UPDATE mothers SET last_visit = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (req.visit_date, req.mother_id),
            )

        # Auto-create reminder for the visit
        visit_label = req.visit_type.replace("_", " ").title()
        reminder_title = f"{visit_label}: {subject_name}" if subject_name else f"{visit_label} scheduled"
        # Set reminder 1 day before visit, or at visit time if it's today/past
        try:
            from datetime import date as date_cls
            visit_d = date_cls.fromisoformat(req.visit_date)
            reminder_dt = datetime.combine(visit_d - timedelta(days=1), datetime.min.time().replace(hour=9))
            if reminder_dt < datetime.utcnow():
                reminder_dt = datetime.utcnow() + timedelta(hours=1)
        except Exception:
            reminder_dt = datetime.utcnow() + timedelta(hours=1)

        conn.execute(
            "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
            (
                reminder_title,
                f"{visit_label} for {subject_name} on {req.visit_date}. {req.notes or ''}".strip(),
                reminder_dt.isoformat(),
                "visit",
            ),
        )

        visit_row = conn.execute("SELECT * FROM visits WHERE id = ?", (visit_id,)).fetchone()

    log_action("schedule_visit", "visit", entity_id=visit_id, details=f"{req.visit_type} - {subject_name}")
    return dict(visit_row)


# --- Reports ---
@router.get("/", response_model=list[ReportResponse])
def list_reports(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM reports ORDER BY report_date DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        return [dict(r) for r in rows]


@router.post("/", response_model=ReportResponse)
def create_report(report: ReportCreate):
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO reports (report_type, title, content, children_count, mothers_count, visits_count, worker_name, report_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (report.report_type, report.title, report.content, report.children_count,
             report.mothers_count, report.visits_count, report.worker_name, str(report.report_date))
        )
        report_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()

    log_action("create_report", "report", entity_id=report_id, details=report.title)
    return dict(row)


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(report_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Report not found")
        return dict(row)


@router.delete("/{report_id}")
def delete_report(report_id: int):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Report not found")
        conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))
    log_action("delete_report", "report", entity_id=report_id)
    return {"status": "deleted"}


# --- Dashboard Stats ---
@router.get("/dashboard/stats")
def dashboard_stats():
    with get_db() as conn:
        children = conn.execute("SELECT COUNT(*) as cnt FROM children").fetchone()["cnt"]
        mothers = conn.execute("SELECT COUNT(*) as cnt FROM mothers").fetchone()["cnt"]
        visits = conn.execute("SELECT COUNT(*) as cnt FROM visits").fetchone()["cnt"]
        reports = conn.execute("SELECT COUNT(*) as cnt FROM reports").fetchone()["cnt"]
        documents = conn.execute("SELECT COUNT(*) as cnt FROM documents").fetchone()["cnt"]
        notes = conn.execute("SELECT COUNT(*) as cnt FROM notes").fetchone()["cnt"]

        recent_visits = conn.execute(
            "SELECT * FROM visits ORDER BY visit_date DESC LIMIT 5"
        ).fetchall()

        return {
            "children_count": children,
            "mothers_count": mothers,
            "visits_count": visits,
            "reports_count": reports,
            "documents_count": documents,
            "notes_count": notes,
            "recent_visits": [dict(v) for v in recent_visits]
        }
