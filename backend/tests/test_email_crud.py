"""Comprehensive tests for the Email router (email.py)."""
import os
from unittest.mock import patch, MagicMock

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


# ── Credentials ──────────────────────────────────────────────────────────


def test_check_credentials_not_configured():
    """GET /api/email/credentials returns configured=false when no creds stored."""
    # Ensure clean state
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'email_credentials'")
    res = client.get("/api/email/credentials", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["configured"] is False


@patch("routers.email.test_imap_connection", return_value=True)
def test_save_credentials_success(mock_imap):
    """POST /api/email/credentials stores credentials when IMAP succeeds."""
    res = client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "chw@example.com", "app_password": "test-pass-1234"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "connected"
    mock_imap.assert_called_once_with("chw@example.com", "test-pass-1234", "imap.gmail.com")


@patch("routers.email.test_imap_connection", return_value=False)
def test_save_credentials_imap_failure(mock_imap):
    """POST /api/email/credentials returns 400 when IMAP connection fails."""
    res = client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "chw@example.com", "app_password": "bad-pass"},
    )
    assert res.status_code == 400
    assert "IMAP" in res.json()["detail"]


def test_save_credentials_validation_error():
    """POST /api/email/credentials rejects invalid data."""
    res = client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "ab", "app_password": ""},  # too short
    )
    assert res.status_code == 422


@patch("routers.email.test_imap_connection", return_value=True)
def test_credentials_round_trip(mock_imap):
    """Save then check credentials shows configured=true, then remove shows false."""
    client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "roundtrip@example.com", "app_password": "pass123"},
    )
    res = client.get("/api/email/credentials", headers=HEADERS)
    assert res.json()["configured"] is True

    res = client.delete("/api/email/credentials", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "removed"

    res = client.get("/api/email/credentials", headers=HEADERS)
    assert res.json()["configured"] is False


# ── Inbox ────────────────────────────────────────────────────────────────


def test_inbox_not_configured():
    """GET /api/email/inbox returns 400 when no credentials."""
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'email_credentials'")
    res = client.get("/api/email/inbox", headers=HEADERS)
    assert res.status_code == 400


@patch("routers.email.test_imap_connection", return_value=True)
@patch("routers.email.fetch_inbox", return_value=[{"subject": "Hello", "from": "a@b.com"}])
def test_inbox_returns_emails(mock_fetch, mock_imap):
    """GET /api/email/inbox returns email list when configured."""
    client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "inbox@example.com", "app_password": "pass123"},
    )
    res = client.get("/api/email/inbox?days=3&limit=5", headers=HEADERS)
    assert res.status_code == 200
    assert len(res.json()["emails"]) == 1
    mock_fetch.assert_called_once()


@patch("routers.email.test_imap_connection", return_value=True)
@patch(
    "routers.email.fetch_inbox",
    return_value=[
        {"subject": "E1", "from": "a@b.com"},
        {"subject": "E2", "from": "c@d.com"},
        {"subject": "E3", "from": "e@f.com"},
    ],
)
def test_inbox_page_format(mock_fetch, mock_imap):
    """GET /api/email/inbox should support page envelope in format=page mode."""
    client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "inbox-page@example.com", "app_password": "pass123"},
    )
    res = client.get("/api/email/inbox?format=page&limit=1&offset=1", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "items" in body
    assert len(body["items"]) == 1
    assert body["pagination"]["limit"] == 1
    assert body["pagination"]["offset"] == 1


# ── Summarize ────────────────────────────────────────────────────────────


def test_summarize_not_configured():
    """GET /api/email/summarize returns 400 when no credentials."""
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'email_credentials'")
    res = client.get("/api/email/summarize", headers=HEADERS)
    assert res.status_code == 400


@patch("routers.email.test_imap_connection", return_value=True)
@patch("routers.email.fetch_inbox", return_value=[])
@patch("routers.email.summarize_inbox", return_value={"summary": "No emails"})
def test_summarize_success(mock_summarize, mock_fetch, mock_imap):
    """GET /api/email/summarize returns summary when configured."""
    client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "sum@example.com", "app_password": "pass123"},
    )
    res = client.get("/api/email/summarize?days=3&target_language=hi", headers=HEADERS)
    assert res.status_code == 200
    assert "summary" in res.json()


# ── Message by UID ───────────────────────────────────────────────────────


def test_message_not_configured():
    """GET /api/email/message/{uid} returns 400 when no credentials."""
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'email_credentials'")
    res = client.get("/api/email/message/12345", headers=HEADERS)
    assert res.status_code == 400


@patch("routers.email.test_imap_connection", return_value=True)
@patch("routers.email.fetch_email_body", return_value=None)
def test_message_not_found(mock_body, mock_imap):
    """GET /api/email/message/{uid} returns 404 when email not found."""
    client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "msg@example.com", "app_password": "pass123"},
    )
    res = client.get("/api/email/message/99999", headers=HEADERS)
    assert res.status_code == 404


@patch("routers.email.test_imap_connection", return_value=True)
@patch("routers.email.fetch_email_body", return_value={"body": "Hello", "subject": "Test"})
def test_message_success(mock_body, mock_imap):
    """GET /api/email/message/{uid} returns body when found."""
    client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "msg2@example.com", "app_password": "pass123"},
    )
    res = client.get("/api/email/message/12345", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["body"] == "Hello"


# ── Send ─────────────────────────────────────────────────────────────────


def test_send_not_configured():
    """POST /api/email/send returns 400 when no credentials."""
    from database import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'email_credentials'")
    res = client.post(
        "/api/email/send",
        headers=HEADERS,
        json={"to": "recip@example.com", "subject": "Test", "body": "Hi"},
    )
    assert res.status_code == 400


@patch("routers.email.test_imap_connection", return_value=True)
@patch("routers.email.send_email", return_value=True)
def test_send_success(mock_send, mock_imap):
    """POST /api/email/send returns sent status when successful."""
    client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "sender@example.com", "app_password": "pass123"},
    )
    res = client.post(
        "/api/email/send",
        headers=HEADERS,
        json={"to": "recip@example.com", "subject": "Test Subject", "body": "Hello body"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "sent"


@patch("routers.email.test_imap_connection", return_value=True)
@patch("routers.email.send_email", return_value=False)
def test_send_failure(mock_send, mock_imap):
    """POST /api/email/send returns 500 when send fails."""
    client.post(
        "/api/email/credentials",
        headers=HEADERS,
        json={"email": "sender2@example.com", "app_password": "pass123"},
    )
    res = client.post(
        "/api/email/send",
        headers=HEADERS,
        json={"to": "recip@example.com", "subject": "Test", "body": "Hi"},
    )
    assert res.status_code == 500


def test_send_validation_error():
    """POST /api/email/send rejects invalid data."""
    res = client.post(
        "/api/email/send",
        headers=HEADERS,
        json={"to": "", "subject": "", "body": ""},
    )
    assert res.status_code == 422


# ── Compose ──────────────────────────────────────────────────────────────


@patch("routers.email.ai_compose_email", return_value={"subject": "Draft", "body": "Hi"})
def test_compose_success(mock_compose):
    """POST /api/email/compose returns AI-composed email."""
    res = client.post(
        "/api/email/compose",
        headers=HEADERS,
        json={"instruction": "Write a follow-up email about health checkup"},
    )
    assert res.status_code == 200
    assert "subject" in res.json()


@patch("routers.email.ai_compose_email", return_value={"error": "AI unavailable"})
def test_compose_ai_error(mock_compose):
    """POST /api/email/compose returns 503 when AI fails."""
    res = client.post(
        "/api/email/compose",
        headers=HEADERS,
        json={"instruction": "Write something"},
    )
    assert res.status_code == 503


def test_compose_validation_error():
    """POST /api/email/compose rejects empty instruction."""
    res = client.post(
        "/api/email/compose",
        headers=HEADERS,
        json={"instruction": ""},
    )
    assert res.status_code == 422


# ── Auth gate ────────────────────────────────────────────────────────────


def test_email_requires_api_key():
    """All email endpoints require x-api-key header."""
    res = client.get("/api/email/credentials")
    assert res.status_code == 401
