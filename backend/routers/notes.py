from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from fastapi import Query
from models import NoteCreate, NoteResponse, ReminderCreate, ReminderResponse
from database import get_db
from utils.api_response import paginated
from utils.audit import log_action
from datetime import datetime, timedelta, timezone
import json
import logging
import re

router = APIRouter(prefix="/api/notes", tags=["Notes & Reminders"])
logger = logging.getLogger("sahaayak.notes")


def _load_app_config(key: str) -> dict | None:
    """Load a JSON value from the app_config table."""
    try:
        with get_db() as conn:
            row = conn.execute("SELECT value FROM app_config WHERE key = ?", (key,)).fetchone()
        if row:
            return json.loads(row["value"])
    except Exception:
        pass
    return None


def _notify_reminder_created(reminder_id: int, title: str, description: str | None, due_date: datetime):
    """Send email confirmation and push reminder to Google Calendar on creation."""
    # 1. Email confirmation
    try:
        email_creds = _load_app_config("email_credentials")
        if email_creds:
            from utils.email_reader import send_email
            send_email(
                email_creds["email"],
                email_creds["app_password"],
                email_creds["email"],
                f"✅ Reminder Set: {title}",
                f"A new reminder has been created.\n\nTitle: {title}\nDetails: {description or 'N/A'}\nDue: {due_date.isoformat()}\n\n— Sahaayak Seva",
            )
    except Exception as e:
        logger.warning("Reminder creation email failed for id=%s: %s", reminder_id, e)

    # 2. Google Calendar sync
    try:
        cal_creds = _load_app_config("calendar_credentials")
        if cal_creds:
            from utils.calendar import create_event
            uid = create_event(
                cal_creds["email"],
                cal_creds["app_password"],
                title,
                description or "",
                due_date,
            )
            if uid:
                with get_db() as conn:
                    conn.execute(
                        "UPDATE reminders SET calendar_event_uid = ? WHERE id = ?",
                        (uid, reminder_id),
                    )
    except Exception as e:
        logger.warning("Reminder calendar sync failed for id=%s: %s", reminder_id, e)


# --- Notes ---
@router.get("/")
def list_notes(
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
            "SELECT * FROM notes ORDER BY updated_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) AS cnt FROM notes").fetchone()["cnt"]
        items = [dict(r) for r in rows]
        if response_format == "page":
            return paginated(items, total, limit, offset)
        return items


@router.post("/", response_model=NoteResponse)
def create_note(note: NoteCreate):
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO notes (title, content, category, tags) VALUES (?, ?, ?, ?)",
            (note.title, note.content, note.category, note.tags)
        )
        note_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()

    log_action("create_note", "note", entity_id=note_id, details=note.title)
    return dict(row)


@router.get("/{note_id}", response_model=NoteResponse)
def get_note(note_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Note not found")
        return dict(row)


@router.put("/{note_id}", response_model=NoteResponse)
def update_note(note_id: int, note: NoteCreate):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM notes WHERE id = ?", (note_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Note not found")
        conn.execute(
            "UPDATE notes SET title=?, content=?, category=?, tags=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (note.title, note.content, note.category, note.tags, note_id)
        )
        row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()

    log_action("update_note", "note", entity_id=note_id)
    return dict(row)


@router.delete("/{note_id}")
def delete_note(note_id: int):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM notes WHERE id = ?", (note_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Note not found")
        conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    log_action("delete_note", "note", entity_id=note_id)
    return {"status": "deleted"}


# --- Reminders ---
@router.get("/reminders/all")
def list_reminders(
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
            "SELECT * FROM reminders ORDER BY due_date ASC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) AS cnt FROM reminders").fetchone()["cnt"]
        items = [dict(r) for r in rows]
        if response_format == "page":
            return paginated(items, total, limit, offset)
        return items


@router.get("/reminders/pending")
def pending_reminders(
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
            "SELECT * FROM reminders WHERE is_completed = 0 ORDER BY due_date ASC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        total = conn.execute(
            "SELECT COUNT(*) AS cnt FROM reminders WHERE is_completed = 0"
        ).fetchone()["cnt"]
        items = [dict(r) for r in rows]
        if response_format == "page":
            return paginated(items, total, limit, offset)
        return items


@router.post("/reminders", response_model=ReminderResponse)
def create_reminder(reminder: ReminderCreate):
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
            (reminder.title, reminder.description, reminder.due_date.isoformat(), reminder.category)
        )
        reminder_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (reminder_id,)).fetchone()

    log_action("create_reminder", "reminder", entity_id=reminder_id, details=reminder.title)

    # Fire-and-forget: email confirmation + calendar sync
    _notify_reminder_created(reminder_id, reminder.title, reminder.description, reminder.due_date)

    return dict(row)


@router.put("/reminders/{reminder_id}/complete")
def complete_reminder(reminder_id: int):
    with get_db() as conn:
        conn.execute("UPDATE reminders SET is_completed = 1 WHERE id = ?", (reminder_id,))
    log_action("complete_reminder", "reminder", entity_id=reminder_id)
    return {"status": "completed"}


@router.delete("/reminders/{reminder_id}")
def delete_reminder(reminder_id: int):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Reminder not found")
        conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
    log_action("delete_reminder", "reminder", entity_id=reminder_id)
    return {"status": "deleted"}


def _ics_escape(text: str) -> str:
    """Escape special characters for iCalendar format."""
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return text.replace("\n", "\\n")


def _format_ics_datetime(dt_val) -> str:
    """Convert ISO datetime string or datetime object to iCal TZID-free UTC format."""
    # PostgreSQL returns datetime objects; SQLite returns strings
    if isinstance(dt_val, datetime):
        return dt_val.strftime("%Y%m%dT%H%M%SZ")
    dt_str = str(dt_val).replace("Z", "").replace("+00:00", "")
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(dt_str, fmt)
            return dt.strftime("%Y%m%dT%H%M%SZ")
        except ValueError:
            continue
    return datetime.now().strftime("%Y%m%dT%H%M%SZ")


@router.get("/reminders/{reminder_id}/ical")
def export_reminder_ical(reminder_id: int):
    """Export a single reminder as a downloadable .ics calendar file."""
    with get_db() as conn:
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Reminder not found")
        reminder = dict(row)

    dtstart = _format_ics_datetime(reminder["due_date"])
    # 1-hour event by default
    try:
        start_dt = datetime.strptime(dtstart, "%Y%m%dT%H%M%SZ")
        end_dt = start_dt + timedelta(hours=1)
        dtend = end_dt.strftime("%Y%m%dT%H%M%SZ")
    except ValueError:
        dtend = dtstart

    title = _ics_escape(reminder["title"])
    desc = _ics_escape(reminder.get("description") or "")
    category = reminder.get("category") or "general"
    now = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    ics = (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//SahaayakSeva//Reminder//EN\r\n"
        "CALSCALE:GREGORIAN\r\n"
        "METHOD:PUBLISH\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:seva-reminder-{reminder_id}@sahaayakseva\r\n"
        f"DTSTAMP:{now}\r\n"
        f"DTSTART:{dtstart}\r\n"
        f"DTEND:{dtend}\r\n"
        f"SUMMARY:{title}\r\n"
        f"DESCRIPTION:{desc}\r\n"
        f"CATEGORIES:{_ics_escape(category)}\r\n"
        "BEGIN:VALARM\r\n"
        "TRIGGER:-PT15M\r\n"
        "ACTION:DISPLAY\r\n"
        f"DESCRIPTION:Reminder: {title}\r\n"
        "END:VALARM\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )

    safe_filename = re.sub(r'[^\w\s-]', '', reminder["title"])[:50].strip().replace(' ', '_')
    return Response(
        content=ics,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="{safe_filename}.ics"'},
    )

