"""Comprehensive tests for the Chat & Memory router."""
import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


# --- Memory CRUD ---
def test_save_memory():
    res = client.post("/api/chat/memory", headers=HEADERS, json={
        "key": "test_preference", "value": "likes tea", "category": "personal"
    })
    assert res.status_code == 200
    body = res.json()
    assert body["key"] == "test_preference"
    assert body["value"] == "likes tea"


def test_save_memory_upsert():
    # Create
    client.post("/api/chat/memory", headers=HEADERS, json={
        "key": "upsert_test", "value": "v1"
    })
    # Update same key
    res = client.post("/api/chat/memory", headers=HEADERS, json={
        "key": "upsert_test", "value": "v2"
    })
    assert res.status_code == 200
    assert res.json()["value"] == "v2"


def test_list_memories():
    res = client.get("/api/chat/memory", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_delete_memory():
    create_res = client.post("/api/chat/memory", headers=HEADERS, json={
        "key": "to_delete", "value": "bye"
    })
    memory_id = create_res.json()["id"]
    res = client.delete(f"/api/chat/memory/{memory_id}", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"


def test_delete_memory_not_found():
    res = client.delete("/api/chat/memory/999999", headers=HEADERS)
    assert res.status_code == 404


def test_save_memory_validation_missing_key():
    res = client.post("/api/chat/memory", headers=HEADERS, json={
        "value": "only value"
    })
    assert res.status_code == 422


def test_save_memory_validation_missing_value():
    res = client.post("/api/chat/memory", headers=HEADERS, json={
        "key": "only key"
    })
    assert res.status_code == 422
