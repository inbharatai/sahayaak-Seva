"""Google Calendar integration via CalDAV — uses Gmail App Password, no OAuth."""
import logging
import uuid
from datetime import datetime, timedelta

logger = logging.getLogger("sahaayak.calendar")

CALDAV_URL_TEMPLATE = "https://www.google.com/calendar/dav/{email}/events/"


def _get_client(email: str, app_password: str):
    """Return a caldav.DAVClient connected to Google Calendar."""
    try:
        import caldav
    except ImportError:
        logger.warning("caldav package not installed — run: pip install caldav")
        return None
    url = CALDAV_URL_TEMPLATE.format(email=email)
    return caldav.DAVClient(url=url, username=email, password=app_password)


def test_caldav_connection(email: str, app_password: str) -> bool:
    """Validate CalDAV credentials against Google Calendar. Returns True on success."""
    try:
        client = _get_client(email, app_password)
        if not client:
            return False
        principal = client.principal()
        # Access calendars to confirm auth works
        cals = principal.calendars()
        return len(cals) >= 0  # even 0 calendars means auth succeeded
    except Exception as e:
        logger.warning("CalDAV connection test failed: %s", e)
        return False


def _get_primary_calendar(email: str, app_password: str):
    """Get the user's primary Google Calendar."""
    try:
        client = _get_client(email, app_password)
        if not client:
            return None
        principal = client.principal()
        calendars = principal.calendars()
        if not calendars:
            return None
        # The first calendar is typically the primary one
        return calendars[0]
    except Exception as e:
        logger.warning("Failed to get calendar: %s", e)
        return None


def create_event(
    email: str,
    app_password: str,
    title: str,
    description: str,
    due_date: datetime,
    duration_hours: int = 1,
) -> str | None:
    """Create a calendar event. Returns the event UID or None on failure."""
    cal = _get_primary_calendar(email, app_password)
    if not cal:
        return None

    try:
        uid = f"seva-reminder-{due_date.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}@sahaayakseva"
        dtstart = due_date.strftime("%Y%m%dT%H%M%S")
        dtend = (due_date + timedelta(hours=duration_hours)).strftime("%Y%m%dT%H%M%S")
        now = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

        vcal = (
            "BEGIN:VCALENDAR\r\n"
            "VERSION:2.0\r\n"
            "PRODID:-//SahaayakSeva//Calendar//EN\r\n"
            "BEGIN:VEVENT\r\n"
            f"UID:{uid}\r\n"
            f"DTSTAMP:{now}\r\n"
            f"DTSTART:{dtstart}\r\n"
            f"DTEND:{dtend}\r\n"
            f"SUMMARY:{_ics_escape(title)}\r\n"
            f"DESCRIPTION:{_ics_escape(description or '')}\r\n"
            "STATUS:CONFIRMED\r\n"
            "END:VEVENT\r\n"
            "END:VCALENDAR\r\n"
        )

        cal.save_event(vcal)
        logger.info("Calendar event created: %s", title)
        return uid
    except Exception as e:
        logger.warning("Failed to create calendar event: %s", e)
        return None


def list_events(
    email: str,
    app_password: str,
    days_ahead: int = 30,
) -> list[dict]:
    """List upcoming events from the primary calendar."""
    cal = _get_primary_calendar(email, app_password)
    if not cal:
        return []

    try:
        start = datetime.utcnow()
        end = start + timedelta(days=days_ahead)
        events = cal.date_search(start=start, end=end, expand=True)

        result = []
        for event in events:
            try:
                vevent = event.vobject_instance.vevent
                result.append({
                    "uid": str(vevent.uid.value) if hasattr(vevent, "uid") else "",
                    "summary": str(vevent.summary.value) if hasattr(vevent, "summary") else "",
                    "description": str(vevent.description.value) if hasattr(vevent, "description") else "",
                    "dtstart": str(vevent.dtstart.value) if hasattr(vevent, "dtstart") else "",
                    "dtend": str(vevent.dtend.value) if hasattr(vevent, "dtend") else "",
                })
            except Exception:
                continue
        return result
    except Exception as e:
        logger.warning("Failed to list calendar events: %s", e)
        return []


def delete_event(email: str, app_password: str, event_uid: str) -> bool:
    """Delete a calendar event by UID. Returns True on success."""
    cal = _get_primary_calendar(email, app_password)
    if not cal:
        return False

    try:
        events = cal.events()
        for event in events:
            try:
                vevent = event.vobject_instance.vevent
                if hasattr(vevent, "uid") and str(vevent.uid.value) == event_uid:
                    event.delete()
                    logger.info("Calendar event deleted: %s", event_uid)
                    return True
            except Exception:
                continue
        return False
    except Exception as e:
        logger.warning("Failed to delete calendar event: %s", e)
        return False


def _ics_escape(text: str) -> str:
    """Escape special characters for iCalendar format per RFC 5545."""
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return text.replace("\n", "\\n").replace(":", "\\:")
