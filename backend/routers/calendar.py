"""Google Calendar router — mirrors the email router pattern (app_config credentials)."""
import json

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from database import get_db
from models import CalendarCredentials
from utils.api_response import paginated
from utils.audit import log_action
from utils.calendar import (
    test_caldav_connection,
    create_event,
    list_events,
    delete_event,
)

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


class CalendarEventCreate(BaseModel):
    title: str
    description: str = ""
    due_date: str = ""


def _get_credentials() -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT value FROM app_config WHERE key = 'calendar_credentials'"
        ).fetchone()
    if not row:
        return None
    return json.loads(row["value"])


@router.get("/status")
def calendar_status():
    """Health-check: report whether calendar credentials are configured."""
    creds = _get_credentials()
    return {"configured": creds is not None, "email": creds.get("email") if creds else None}


@router.get("/credentials")
def check_credentials():
    """Check if Google Calendar is connected."""
    creds = _get_credentials()
    return {"configured": creds is not None}


@router.post("/credentials")
def save_credentials(req: CalendarCredentials):
    """Connect Google Calendar using Gmail + App Password (CalDAV)."""
    if not test_caldav_connection(req.email, req.app_password):
        raise HTTPException(400, "CalDAV connection failed. Check credentials and ensure 2-Step Verification + App Passwords are enabled.")

    creds = json.dumps({"email": req.email, "app_password": req.app_password})
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO app_config (key, value) VALUES ('calendar_credentials', ?)",
            (creds,),
        )
    log_action("create", "calendar_config", details=f"email={req.email}")
    return {"status": "connected"}


@router.delete("/credentials")
def remove_credentials():
    """Disconnect Google Calendar."""
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'calendar_credentials'")
    log_action("delete", "calendar_config")
    return {"status": "removed"}


@router.get("/events")
def get_events(
    days_ahead: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    response_format: str = Query(
        default="list",
        pattern="^(list|page)$",
        alias="format",
        description="Response format: list (default wrapper) or page",
    ),
):
    """List upcoming events from connected Google Calendar."""
    creds = _get_credentials()
    if not creds:
        raise HTTPException(400, "Google Calendar not configured")
    events = list_events(creds["email"], creds["app_password"], days_ahead)

    if response_format == "page":
        items = events[offset: offset + limit]
        return paginated(items, len(events), limit, offset)

    return {"events": events}


@router.post("/events")
def push_event(req: CalendarEventCreate):
    """Manually push an event to Google Calendar."""
    creds = _get_credentials()
    if not creds:
        raise HTTPException(400, "Google Calendar not configured")

    from datetime import datetime
    try:
        dt = datetime.fromisoformat(req.due_date) if req.due_date else datetime.utcnow()
    except ValueError:
        raise HTTPException(400, "Invalid due_date format. Use ISO format (YYYY-MM-DDTHH:MM:SS)")

    uid = create_event(creds["email"], creds["app_password"], req.title, req.description, dt)
    if not uid:
        raise HTTPException(500, "Failed to create calendar event")

    log_action("create", "calendar_event", details=f"title={req.title}")
    return {"status": "created", "event_uid": uid}


@router.delete("/events/{event_uid}")
def remove_event(event_uid: str):
    """Delete an event from Google Calendar by UID."""
    creds = _get_credentials()
    if not creds:
        raise HTTPException(400, "Google Calendar not configured")

    success = delete_event(creds["email"], creds["app_password"], event_uid)
    if not success:
        raise HTTPException(404, "Event not found or could not be deleted")

    log_action("delete", "calendar_event", details=f"uid={event_uid}")
    return {"status": "deleted"}
