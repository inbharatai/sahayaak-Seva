import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app


def _headers():
    return {"x-api-key": "test-secret"}


def test_visit_rejects_unknown_foreign_keys():
    client = TestClient(app)
    payload = {
        "visit_type": "home_visit",
        "mother_id": 999999,
        "child_id": 999999,
        "visit_date": "2026-03-13",
        "notes": "test",
        "worker_name": "tester",
        "location": "field",
    }
    res = client.post("/api/reports/visits", headers=_headers(), json=payload)
    assert res.status_code == 400


def test_reports_list_supports_pagination_params():
    client = TestClient(app)
    res = client.get("/api/reports/?limit=10&offset=0", headers=_headers())
    assert res.status_code == 200
    assert isinstance(res.json(), list)
