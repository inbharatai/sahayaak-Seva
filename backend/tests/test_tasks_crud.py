"""Comprehensive tests for the Tasks router."""
import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}

VALID_TASK = {
    "title": "Test Task",
    "description": "Task description",
    "due_at": "2025-12-31T09:00:00",
    "priority": "medium",
}


def test_create_task_success():
    res = client.post("/api/tasks/", headers=HEADERS, json=VALID_TASK)
    assert res.status_code == 200
    body = res.json()
    assert body["title"] == "Test Task"
    assert body["priority"] == "medium"
    assert body["status"] == "active"
    assert body["id"] > 0


def test_create_task_high_priority():
    res = client.post("/api/tasks/", headers=HEADERS, json={
        **VALID_TASK, "title": "Urgent Task", "priority": "high"
    })
    assert res.status_code == 200
    assert res.json()["priority"] == "high"


def test_create_task_invalid_priority_rejected():
    res = client.post("/api/tasks/", headers=HEADERS, json={
        **VALID_TASK, "priority": "critical"
    })
    assert res.status_code == 422


def test_create_task_blank_title_rejected():
    res = client.post("/api/tasks/", headers=HEADERS, json={
        **VALID_TASK, "title": ""
    })
    assert res.status_code == 422


def test_list_tasks():
    res = client.get("/api/tasks/", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_list_tasks_filter_active():
    res = client.get("/api/tasks/?status=active", headers=HEADERS)
    assert res.status_code == 200
    for task in res.json():
        assert task["status"] == "active"


def test_update_task_title():
    create = client.post("/api/tasks/", headers=HEADERS, json=VALID_TASK)
    task_id = create.json()["id"]
    res = client.put(f"/api/tasks/{task_id}", headers=HEADERS, json={"title": "Updated Title"})
    assert res.status_code == 200
    assert res.json()["title"] == "Updated Title"


def test_update_task_priority():
    create = client.post("/api/tasks/", headers=HEADERS, json=VALID_TASK)
    task_id = create.json()["id"]
    res = client.put(f"/api/tasks/{task_id}", headers=HEADERS, json={"priority": "high"})
    assert res.status_code == 200
    assert res.json()["priority"] == "high"


def test_update_task_invalid_priority_rejected():
    create = client.post("/api/tasks/", headers=HEADERS, json=VALID_TASK)
    task_id = create.json()["id"]
    res = client.put(f"/api/tasks/{task_id}", headers=HEADERS, json={"priority": "urgent"})
    assert res.status_code == 422


def test_update_task_invalid_status_rejected():
    create = client.post("/api/tasks/", headers=HEADERS, json=VALID_TASK)
    task_id = create.json()["id"]
    res = client.put(f"/api/tasks/{task_id}", headers=HEADERS, json={"status": "cancelled"})
    assert res.status_code == 422


def test_update_task_empty_body_rejected():
    create = client.post("/api/tasks/", headers=HEADERS, json=VALID_TASK)
    task_id = create.json()["id"]
    res = client.put(f"/api/tasks/{task_id}", headers=HEADERS, json={})
    assert res.status_code == 400


def test_update_nonexistent_task():
    res = client.put("/api/tasks/99999", headers=HEADERS, json={"title": "x"})
    assert res.status_code == 404


def test_complete_task():
    create = client.post("/api/tasks/", headers=HEADERS, json=VALID_TASK)
    task_id = create.json()["id"]
    res = client.post(f"/api/tasks/{task_id}/complete", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "completed"


def test_complete_nonexistent_task():
    res = client.post("/api/tasks/99999/complete", headers=HEADERS)
    assert res.status_code == 404


def test_delete_task():
    create = client.post("/api/tasks/", headers=HEADERS, json=VALID_TASK)
    task_id = create.json()["id"]
    res = client.delete(f"/api/tasks/{task_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"


def test_delete_nonexistent_task():
    res = client.delete("/api/tasks/99999", headers=HEADERS)
    assert res.status_code == 404


def test_task_ical_export():
    create = client.post("/api/tasks/", headers=HEADERS, json=VALID_TASK)
    task_id = create.json()["id"]
    res = client.get(f"/api/tasks/{task_id}/ical", headers=HEADERS)
    assert res.status_code == 200
    assert "BEGIN:VCALENDAR" in res.text
    assert "VTODO" in res.text


def test_task_ical_nonexistent():
    res = client.get("/api/tasks/99999/ical", headers=HEADERS)
    assert res.status_code == 404


def test_list_completed_tasks():
    # Create and complete a task
    create = client.post("/api/tasks/", headers=HEADERS, json={
        **VALID_TASK, "title": "To Complete"
    })
    task_id = create.json()["id"]
    client.post(f"/api/tasks/{task_id}/complete", headers=HEADERS)
    res = client.get("/api/tasks/?status=completed", headers=HEADERS)
    assert res.status_code == 200
    titles = [t["title"] for t in res.json()]
    assert "To Complete" in titles
