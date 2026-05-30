"""Comprehensive tests for the Calendar router (calendar.py)."""
import os
from unittest.mock import patch

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


# ── Credentials ──────────────────────────────────────────────────────────


def test_check_credentials_not_configured():
    """GET /api/calendar/credentials returns configured=false when no creds stored."""
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'calendar_credentials'")
    res = client.get("/api/calendar/credentials", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["configured"] is False


@patch("routers.calendar.test_caldav_connection", return_value=True)
def test_save_credentials_success(mock_caldav):
    """POST /api/calendar/credentials stores credentials when CalDAV succeeds."""
    res = client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "cal@example.com", "app_password": "cal-pass-1234"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "connected"
    mock_caldav.assert_called_once_with("cal@example.com", "cal-pass-1234")


@patch("routers.calendar.test_caldav_connection", return_value=False)
def test_save_credentials_caldav_failure(mock_caldav):
    """POST /api/calendar/credentials returns 400 when CalDAV fails."""
    res = client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "cal@example.com", "app_password": "bad-pass"},
    )
    assert res.status_code == 400
    assert "CalDAV" in res.json()["detail"]


def test_save_credentials_validation_error():
    """POST /api/calendar/credentials rejects invalid data."""
    res = client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "ab", "app_password": ""},  # too short
    )
    assert res.status_code == 422


@patch("routers.calendar.test_caldav_connection", return_value=True)
def test_credentials_round_trip(mock_caldav):
    """Save credentials, verify configured, remove, verify unconfigured."""
    client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "rt@example.com", "app_password": "pass123"},
    )
    res = client.get("/api/calendar/credentials", headers=HEADERS)
    assert res.json()["configured"] is True

    res = client.delete("/api/calendar/credentials", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "removed"

    res = client.get("/api/calendar/credentials", headers=HEADERS)
    assert res.json()["configured"] is False


# ── Events: List ─────────────────────────────────────────────────────────


def test_list_events_not_configured():
    """GET /api/calendar/events returns 400 when no credentials."""
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'calendar_credentials'")
    res = client.get("/api/calendar/events", headers=HEADERS)
    assert res.status_code == 400


@patch("routers.calendar.test_caldav_connection", return_value=True)
@patch("routers.calendar.list_events", return_value=[{"title": "Checkup", "start": "2025-06-10"}])
def test_list_events_success(mock_list, mock_caldav):
    """GET /api/calendar/events returns events when configured."""
    client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "events@example.com", "app_password": "pass123"},
    )
    res = client.get("/api/calendar/events?days_ahead=7", headers=HEADERS)
    assert res.status_code == 200
    assert len(res.json()["events"]) == 1


@patch("routers.calendar.test_caldav_connection", return_value=True)
@patch(
    "routers.calendar.list_events",
    return_value=[
        {"title": "E1", "start": "2025-06-10"},
        {"title": "E2", "start": "2025-06-11"},
        {"title": "E3", "start": "2025-06-12"},
    ],
)
def test_list_events_page_format(mock_list, mock_caldav):
    """GET /api/calendar/events should support page envelope in format=page mode."""
    client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "events-page@example.com", "app_password": "pass123"},
    )
    res = client.get("/api/calendar/events?days_ahead=7&format=page&limit=1&offset=1", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "items" in body
    assert len(body["items"]) == 1
    assert body["pagination"]["limit"] == 1
    assert body["pagination"]["offset"] == 1


def test_list_events_invalid_days_ahead():
    """GET /api/calendar/events rejects days_ahead < 1 or > 365."""
    res = client.get("/api/calendar/events?days_ahead=0", headers=HEADERS)
    assert res.status_code == 422
    res = client.get("/api/calendar/events?days_ahead=999", headers=HEADERS)
    assert res.status_code == 422


# ── Events: Create ───────────────────────────────────────────────────────


def test_create_event_not_configured():
    """POST /api/calendar/events returns 400 when no credentials."""
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'calendar_credentials'")
    res = client.post(
        "/api/calendar/events",
        headers=HEADERS,
        json={"title": "Home Visit", "due_date": "2025-06-15T10:00:00"},
    )
    assert res.status_code == 400


@patch("routers.calendar.test_caldav_connection", return_value=True)
@patch("routers.calendar.create_event", return_value="ev-uid-123")
def test_create_event_success(mock_create, mock_caldav):
    """POST /api/calendar/events creates event and returns UID."""
    client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "create@example.com", "app_password": "pass123"},
    )
    res = client.post(
        "/api/calendar/events",
        headers=HEADERS,
        json={"title": "Home Visit", "description": "Visit to village", "due_date": "2025-06-15T10:00:00"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "created"
    assert body["event_uid"] == "ev-uid-123"


@patch("routers.calendar.test_caldav_connection", return_value=True)
@patch("routers.calendar.create_event", return_value=None)
def test_create_event_failure(mock_create, mock_caldav):
    """POST /api/calendar/events returns 500 when creation fails."""
    client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "fail@example.com", "app_password": "pass123"},
    )
    res = client.post(
        "/api/calendar/events",
        headers=HEADERS,
        json={"title": "Broken Event", "due_date": "2025-06-15T10:00:00"},
    )
    assert res.status_code == 500


@patch("routers.calendar.test_caldav_connection", return_value=True)
def test_create_event_invalid_date(mock_caldav):
    """POST /api/calendar/events returns 400 for invalid due_date format."""
    client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "date@example.com", "app_password": "pass123"},
    )
    res = client.post(
        "/api/calendar/events",
        headers=HEADERS,
        json={"title": "Bad Date", "due_date": "not-a-date"},
    )
    assert res.status_code == 400
    assert "ISO" in res.json()["detail"]


# ── Events: Delete ───────────────────────────────────────────────────────


def test_delete_event_not_configured():
    """DELETE /api/calendar/events/{uid} returns 400 when no credentials."""
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'calendar_credentials'")
    res = client.delete("/api/calendar/events/some-uid", headers=HEADERS)
    assert res.status_code == 400


@patch("routers.calendar.test_caldav_connection", return_value=True)
@patch("routers.calendar.delete_event", return_value=True)
def test_delete_event_success(mock_del, mock_caldav):
    """DELETE /api/calendar/events/{uid} deletes event."""
    client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "del@example.com", "app_password": "pass123"},
    )
    res = client.delete("/api/calendar/events/ev-uid-123", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"


@patch("routers.calendar.test_caldav_connection", return_value=True)
@patch("routers.calendar.delete_event", return_value=False)
def test_delete_event_not_found(mock_del, mock_caldav):
    """DELETE /api/calendar/events/{uid} returns 404 when event not found."""
    client.post(
        "/api/calendar/credentials",
        headers=HEADERS,
        json={"email": "del404@example.com", "app_password": "pass123"},
    )
    res = client.delete("/api/calendar/events/nonexistent", headers=HEADERS)
    assert res.status_code == 404


# ── Auth gate ────────────────────────────────────────────────────────────


def test_calendar_requires_api_key():
    """All calendar endpoints require x-api-key header."""
    res = client.get("/api/calendar/credentials")
    assert res.status_code == 401
