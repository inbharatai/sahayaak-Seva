"""Comprehensive tests for Notes & Reminders router."""
import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


# --- Notes ---
def test_create_note():
    res = client.post("/api/notes/", headers=HEADERS, json={
        "title": "Test Note",
        "content": "Some content here",
        "category": "health",
        "tags": "test,note",
    })
    assert res.status_code == 200
    body = res.json()
    assert body["title"] == "Test Note"
    assert body["category"] == "health"
    assert body["id"] > 0


def test_list_notes():
    res = client.get("/api/notes/", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_list_notes_pagination():
    res = client.get("/api/notes/?limit=3&offset=0", headers=HEADERS)
    assert res.status_code == 200
    assert len(res.json()) <= 3


def test_get_note():
    create_res = client.post("/api/notes/", headers=HEADERS, json={
        "title": "Get Note", "content": "Content"
    })
    note_id = create_res.json()["id"]
    res = client.get(f"/api/notes/{note_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["title"] == "Get Note"


def test_get_note_not_found():
    res = client.get("/api/notes/999999", headers=HEADERS)
    assert res.status_code == 404


def test_update_note():
    create_res = client.post("/api/notes/", headers=HEADERS, json={
        "title": "Original", "content": "Original content"
    })
    note_id = create_res.json()["id"]
    res = client.put(f"/api/notes/{note_id}", headers=HEADERS, json={
        "title": "Updated", "content": "Updated content"
    })
    assert res.status_code == 200
    assert res.json()["title"] == "Updated"


def test_update_note_not_found():
    res = client.put("/api/notes/999999", headers=HEADERS, json={
        "title": "Nope", "content": "Nope"
    })
    assert res.status_code == 404


def test_delete_note():
    create_res = client.post("/api/notes/", headers=HEADERS, json={
        "title": "To Delete", "content": "Will be deleted"
    })
    note_id = create_res.json()["id"]
    res = client.delete(f"/api/notes/{note_id}", headers=HEADERS)
    assert res.status_code == 200
    # Verify gone
    res2 = client.get(f"/api/notes/{note_id}", headers=HEADERS)
    assert res2.status_code == 404


def test_delete_note_not_found():
    res = client.delete("/api/notes/999999", headers=HEADERS)
    assert res.status_code == 404


def test_create_note_validation_missing_title():
    res = client.post("/api/notes/", headers=HEADERS, json={"content": "No title"})
    assert res.status_code == 422


def test_create_note_validation_missing_content():
    res = client.post("/api/notes/", headers=HEADERS, json={"title": "No content"})
    assert res.status_code == 422


def test_create_note_validation_empty_title():
    res = client.post("/api/notes/", headers=HEADERS, json={"title": "", "content": "C"})
    assert res.status_code == 422


# --- Reminders ---
def test_create_reminder():
    res = client.post("/api/notes/reminders", headers=HEADERS, json={
        "title": "Test Reminder",
        "description": "Do something",
        "due_date": "2026-06-01T10:00:00",
        "category": "visit",
    })
    assert res.status_code == 200
    body = res.json()
    assert body["title"] == "Test Reminder"
    assert body["is_completed"] == 0


def test_list_reminders():
    res = client.get("/api/notes/reminders/all", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_pending_reminders():
    res = client.get("/api/notes/reminders/pending", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    for r in res.json():
        assert r["is_completed"] == 0


def test_complete_reminder():
    create_res = client.post("/api/notes/reminders", headers=HEADERS, json={
        "title": "Complete Me", "due_date": "2026-06-01T10:00:00"
    })
    reminder_id = create_res.json()["id"]
    res = client.put(f"/api/notes/reminders/{reminder_id}/complete", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "completed"


def test_delete_reminder():
    create_res = client.post("/api/notes/reminders", headers=HEADERS, json={
        "title": "Delete Me", "due_date": "2026-06-01T10:00:00"
    })
    reminder_id = create_res.json()["id"]
    res = client.delete(f"/api/notes/reminders/{reminder_id}", headers=HEADERS)
    assert res.status_code == 200


def test_delete_reminder_not_found():
    res = client.delete("/api/notes/reminders/999999", headers=HEADERS)
    assert res.status_code == 404


def test_create_reminder_validation_missing_title():
    res = client.post("/api/notes/reminders", headers=HEADERS, json={
        "due_date": "2026-06-01T10:00:00"
    })
    assert res.status_code == 422


def test_reminder_ical_export():
    create_res = client.post("/api/notes/reminders", headers=HEADERS, json={
        "title": "Calendar Reminder", "due_date": "2026-06-15T14:00:00"
    })
    reminder_id = create_res.json()["id"]
    res = client.get(f"/api/notes/reminders/{reminder_id}/ical", headers=HEADERS)
    assert res.status_code == 200
    assert res.headers["content-type"] == "text/calendar; charset=utf-8"
    body = res.text
    assert "BEGIN:VCALENDAR" in body
    assert "Calendar Reminder" in body
    assert "END:VCALENDAR" in body


def test_reminder_ical_not_found():
    res = client.get("/api/notes/reminders/999999/ical", headers=HEADERS)
    assert res.status_code == 404
