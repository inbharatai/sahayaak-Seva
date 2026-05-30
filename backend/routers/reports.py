from datetime import datetime, timedelta, date as date_type
import json
from collections import OrderedDict
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi import Query
from pydantic import BaseModel, Field
from models import ReportCreate, ReportResponse, VisitCreate, VisitResponse
from database import get_db
from utils.audit import log_action
from utils.api_response import paginated
from utils.ai import ai_complete, _sanitize_external

router = APIRouter(prefix="/api/reports", tags=["Reports"])

# Capped LRU cache for daily AI summaries — max 14 entries (2 weeks).
# Uses OrderedDict so the oldest entry is always evicted first.
_SUMMARY_CACHE_MAX = 14
_daily_summary_cache: OrderedDict = OrderedDict()


# --- Visits ---
@router.get("/visits")
def list_visits(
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
            "SELECT * FROM visits ORDER BY visit_date DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) AS cnt FROM visits").fetchone()["cnt"]
        items = [dict(r) for r in rows]
        if response_format == "page":
            return paginated(items, total, limit, offset)
        return items


@router.post("/visits", response_model=VisitResponse)
def create_visit(visit: VisitCreate):
    with get_db() as conn:
        if visit.mother_id is not None:
            mother_exists = conn.execute("SELECT 1 FROM patients WHERE id = ?", (visit.mother_id,)).fetchone()
            if not mother_exists:
                raise HTTPException(status_code=400, detail=f"mother_id {visit.mother_id} does not exist")

        if visit.child_id is not None:
            child_exists = conn.execute("SELECT 1 FROM patients WHERE id = ?", (visit.child_id,)).fetchone()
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
                "UPDATE patients SET last_visit = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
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
            row = conn.execute("SELECT name FROM patients WHERE id = ?", (req.child_id,)).fetchone()
            if not row:
                raise HTTPException(400, f"child_id {req.child_id} does not exist")
            subject_name = row["name"]
        if req.mother_id:
            row = conn.execute("SELECT name FROM patients WHERE id = ?", (req.mother_id,)).fetchone()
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
                "UPDATE patients SET last_visit = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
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

    # Auto-push to Google Calendar if credentials are configured (non-blocking)
    try:
        import json as _json
        with get_db() as conn:
            cal_row = conn.execute(
                "SELECT value FROM app_config WHERE key = 'calendar_credentials'"
            ).fetchone()
        if cal_row:
            creds = _json.loads(cal_row["value"])
            from utils.calendar import create_event
            visit_label_cal = req.visit_type.replace("_", " ").title()
            event_title = f"Visit: {visit_label_cal}" + (f" — {subject_name}" if subject_name else "")
            event_desc = req.notes or f"{visit_label_cal} scheduled on {req.visit_date}"
            try:
                # Honour any time component in visit_date (ISO datetime) or default to 09:00
                event_dt = datetime.fromisoformat(req.visit_date)
            except ValueError:
                try:
                    from datetime import date as _date_cls
                    event_dt = datetime.combine(
                        _date_cls.fromisoformat(req.visit_date),
                        datetime.min.time().replace(hour=9),
                    )
                except Exception:
                    event_dt = datetime.utcnow()
            create_event(creds["email"], creds["app_password"], event_title, event_desc, event_dt)
            log_action("calendar_push_visit", "visit", entity_id=visit_id, details=event_title)
    except Exception as e:
        import logging as _logging
        _logging.getLogger("sahaayak").warning("Calendar push failed for visit %s: %s", visit_id, e)

    return dict(visit_row)


# --- Reports ---
@router.get("/")
def list_reports(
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
            "SELECT * FROM reports ORDER BY report_date DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) AS cnt FROM reports").fetchone()["cnt"]
        items = [dict(r) for r in rows]
        if response_format == "page":
            return paginated(items, total, limit, offset)
        return items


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


@router.get("/{report_id:int}", response_model=ReportResponse)
def get_report(report_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Report not found")
        return dict(row)


@router.delete("/{report_id:int}")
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
        # Count from unified patients table (primary API)
        children_patients = conn.execute("SELECT COUNT(*) as cnt FROM patients WHERE type = 'child'").fetchone()["cnt"]
        mothers_patients = conn.execute("SELECT COUNT(*) as cnt FROM patients WHERE type = 'mother'").fetchone()["cnt"]

        # Also count from legacy children/mothers tables (populated by legacy endpoints)
        children_legacy = conn.execute("SELECT COUNT(*) as cnt FROM children").fetchone()["cnt"]
        mothers_legacy = conn.execute("SELECT COUNT(*) as cnt FROM mothers").fetchone()["cnt"]

        # Deduplicate: legacy records that were migrated into patients are not double-counted
        # because init_db migration only runs once when patients is empty.
        # After migration, children_patients > 0 so no new migrations occur;
        # children_legacy may grow independently via /api/children/.
        # Safe approach: take max to avoid double-counting migrated data.
        children = max(children_patients, children_legacy)
        mothers = max(mothers_patients, mothers_legacy)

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
            "recent_visits": [dict(v) for v in recent_visits],
        }


def _classify_survey_sentiment(payload: dict) -> str:
    urgency = str(payload.get("urgency") or "").lower()
    follow_up_needed = bool(payload.get("follow_up_needed"))
    health_concerns = payload.get("health_concerns") or []

    if urgency == "high" or follow_up_needed or (isinstance(health_concerns, list) and len(health_concerns) > 0):
        return "negative"
    if urgency == "medium":
        return "neutral"
    return "positive"


@router.get("/survey-analytics")
def survey_analytics(
    from_date: Optional[str] = Query(default=None),
    to_date: Optional[str] = Query(default=None),
):
    """Aggregate survey+feedback sentiment distribution for dashboard graphs."""
    with get_db() as conn:
        clauses = ["report_type IN ('survey', 'feedback')"]
        params: list[str] = []

        if from_date:
            clauses.append("report_date >= ?")
            params.append(from_date)
        if to_date:
            clauses.append("report_date <= ?")
            params.append(to_date)

        query = (
            "SELECT report_date, report_type, content "
            "FROM reports "
            f"WHERE {' AND '.join(clauses)} "
            "ORDER BY report_date ASC"
        )
        rows = conn.execute(query, tuple(params)).fetchall()

    sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
    source_counts = {"survey": 0, "feedback": 0}
    daily_trend: dict[str, dict[str, int]] = {}

    for row in rows:
        report_type = str(row["report_type"] or "")
        report_date = str(row["report_date"] or "")
        content_raw = row["content"] or ""

        try:
            payload = json.loads(content_raw) if content_raw else {}
        except (TypeError, ValueError, json.JSONDecodeError):
            payload = {}

        if report_type == "feedback":
            sentiment = str(payload.get("overall_sentiment") or "neutral").lower()
            source_counts["feedback"] += 1
        else:
            sentiment = _classify_survey_sentiment(payload)
            source_counts["survey"] += 1

        if sentiment not in sentiment_counts:
            sentiment = "neutral"
        sentiment_counts[sentiment] += 1

        if report_date not in daily_trend:
            daily_trend[report_date] = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
        daily_trend[report_date][sentiment] += 1

    total = sum(sentiment_counts.values())
    percentages = {
        key: round((value / total) * 100, 2) if total else 0.0
        for key, value in sentiment_counts.items()
    }

    trend = [
        {"date": day, **counts}
        for day, counts in sorted(daily_trend.items(), key=lambda item: item[0])
    ]

    return {
        "total": total,
        "source_counts": source_counts,
        "sentiment_counts": sentiment_counts,
        "percentages": percentages,
        "trend": trend,
    }


# --- Daily AI Summary ---
@router.get("/daily-summary")
def daily_summary(
    target_date: Optional[str] = Query(default=None),
    force_refresh: bool = Query(default=False),
):
    """Generate an AI-powered summary of today's (or specified date's) field activity."""
    import json as _json

    day = target_date or date_type.today().isoformat()

    # Return cached if available and not force-refreshing
    if day in _daily_summary_cache and not force_refresh:
        return _daily_summary_cache[day]

    with get_db() as conn:
        # Gather today's visits
        visits = conn.execute(
            "SELECT * FROM visits WHERE visit_date LIKE ? ORDER BY visit_date",
            (f"{day}%",),
        ).fetchall()

        # Gather today's field survey responses
        surveys = conn.execute(
            "SELECT * FROM field_survey_responses WHERE date_time LIKE ? OR created_at LIKE ? ORDER BY created_at",
            (f"{day}%", f"{day}%"),
        ).fetchall()

        # Gather today's reports (feedback, survey, prescription)
        reports_today = conn.execute(
            "SELECT * FROM reports WHERE report_date LIKE ? OR created_at LIKE ? ORDER BY created_at",
            (f"{day}%", f"{day}%"),
        ).fetchall()

        # Aggregate stats
        children_total = conn.execute("SELECT COUNT(*) as cnt FROM patients WHERE type = 'child'").fetchone()["cnt"]
        mothers_total = conn.execute("SELECT COUNT(*) as cnt FROM patients WHERE type = 'mother'").fetchone()["cnt"]
        high_risk = conn.execute("SELECT COUNT(*) as cnt FROM patients WHERE type = 'mother' AND risk_level = 'high'").fetchone()["cnt"]

    visits_list = [dict(v) for v in visits]
    surveys_list = [dict(s) for s in surveys]
    reports_list = [dict(r) for r in reports_today]

    # Build context for AI
    context_parts = [f"Date: {day}", f"Total children tracked: {children_total}", f"Total mothers tracked: {mothers_total} (high-risk: {high_risk})"]

    if visits_list:
        context_parts.append(f"\n--- VISITS TODAY ({len(visits_list)}) ---")
        for v in visits_list[:20]:
            context_parts.append(f"  - {v.get('visit_type','?')} at {v.get('location','?')}: {(v.get('notes') or '')[:200]}")

    if surveys_list:
        context_parts.append(f"\n--- FIELD SURVEYS TODAY ({len(surveys_list)}) ---")
        for s in surveys_list[:20]:
            context_parts.append(f"  - Village: {s.get('village_name','?')}, Patient: {s.get('patient_name','?')}, Illness: {s.get('patient_illness','?')}, Treatment: {s.get('under_treatment','?')}")

    if reports_list:
        context_parts.append(f"\n--- REPORTS SAVED TODAY ({len(reports_list)}) ---")
        for r in reports_list[:10]:
            content_preview = (r.get("content") or "")[:300]
            context_parts.append(f"  - [{r.get('report_type','?')}] {r.get('title','?')}: {content_preview}")

    context_text = _sanitize_external("\n".join(context_parts), max_chars=8000)

    # No data at all → return empty summary, don't waste an AI call
    if not visits_list and not surveys_list and not reports_list:
        result = {
            "date": day,
            "households_visited": 0,
            "villages_covered": [],
            "health_trends": [],
            "sentiment_overview": None,
            "high_priority_cases": [],
            "impact_stories": [],
            "recommended_followups": [],
            "narrative": "No field activity recorded for this date.",
            "generated": False,
        }
        return result

    prompt = (
        "You are an NGO field operations analyst for RHCF (Rural Health Care Foundation) in India.\n"
        "Based on the following day's field activity data, generate a concise daily summary.\n\n"
        f"{context_text}\n\n"
        "Return ONLY valid JSON with these keys:\n"
        "{\n"
        '  "households_visited": <number>,\n'
        '  "villages_covered": ["village1", "village2"],\n'
        '  "health_trends": ["trend 1", "trend 2"],\n'
        '  "sentiment_overview": "overall mood/reception from feedback if any",\n'
        '  "high_priority_cases": ["case description 1"],\n'
        '  "impact_stories": ["notable positive story or anecdote"],\n'
        '  "recommended_followups": ["follow-up action 1"],\n'
        '  "narrative": "<3-5 sentence executive summary of the day\'s fieldwork>"\n'
        "}"
    )

    raw = ai_complete(prompt, system="You are a precise field operations analyst. Output only JSON.", temperature=0.2, max_tokens=2000)

    # Parse AI response
    import re as _re
    cleaned = _re.sub(r"^```(?:json)?\s*", "", raw, flags=_re.MULTILINE)
    cleaned = _re.sub(r"\s*```$", "", cleaned, flags=_re.MULTILINE).strip()
    try:
        parsed = _json.loads(cleaned)
    except (_json.JSONDecodeError, ValueError):
        parsed = {}

    result = {
        "date": day,
        "households_visited": parsed.get("households_visited", len(surveys_list)),
        "villages_covered": parsed.get("villages_covered", []),
        "health_trends": parsed.get("health_trends", []),
        "sentiment_overview": parsed.get("sentiment_overview"),
        "high_priority_cases": parsed.get("high_priority_cases", []),
        "impact_stories": parsed.get("impact_stories", []),
        "recommended_followups": parsed.get("recommended_followups", []),
        "narrative": parsed.get("narrative", "Summary generation completed."),
        "stats": {
            "visits": len(visits_list),
            "surveys": len(surveys_list),
            "reports": len(reports_list),
            "children_total": children_total,
            "mothers_total": mothers_total,
            "high_risk_mothers": high_risk,
        },
        "generated": True,
    }

    # Cache for the day (LRU evict oldest when over limit)
    _daily_summary_cache[day] = result
    _daily_summary_cache.move_to_end(day)
    while len(_daily_summary_cache) > _SUMMARY_CACHE_MAX:
        _daily_summary_cache.popitem(last=False)
    return result
