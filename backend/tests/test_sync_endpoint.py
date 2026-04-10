import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app


def _headers():
    return {"x-api-key": "test-secret"}


def test_sync_children_item_processed():
    client = TestClient(app)
    payload = {
        "items": [
            {
                "endpoint": "/api/patients/",
                "method": "POST",
                "payload": {
                    "type": "child",
                    "name": "Offline Child",
                    "age_months": 24,
                    "weight": 10.0,
                    "height": 82.0,
                    "gender": "female",
                    "guardian_name": "Test Guardian",
                    "guardian_phone": "9999999999",
                    "notes": "offline sync test",
                },
            }
        ]
    }
    res = client.post("/api/sync", headers=_headers(), json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["synced"] >= 1


def test_sync_rejects_unknown_endpoint_item():
    client = TestClient(app)
    payload = {
        "items": [{"endpoint": "/api/unknown", "method": "POST", "payload": {}}]
    }
    res = client.post("/api/sync", headers=_headers(), json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["results"][0]["status"] == "error"
