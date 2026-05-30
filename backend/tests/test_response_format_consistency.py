"""Contract tests for optional paginated response format across core list endpoints."""
import os

import pytest
from fastapi.testclient import TestClient

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}

PAGED_ENDPOINTS = [
    "/api/patients/",
    "/api/children/",
    "/api/mothers/",
    "/api/field-survey/",
    "/api/reports/",
    "/api/reports/visits",
    "/api/tasks/",
    "/api/notes/",
    "/api/notes/reminders/all",
    "/api/notes/reminders/pending",
]


@pytest.mark.parametrize("path", PAGED_ENDPOINTS)
def test_page_format_contract(path: str):
    response = client.get(f"{path}?format=page&limit=5&offset=0", headers=HEADERS)
    assert response.status_code == 200

    body = response.json()
    assert "items" in body
    assert isinstance(body["items"], list)

    assert "pagination" in body
    pagination = body["pagination"]
    assert pagination["limit"] == 5
    assert pagination["offset"] == 0
    assert isinstance(pagination["total"], int)
    assert isinstance(pagination["count"], int)
    assert isinstance(pagination["has_more"], bool)
