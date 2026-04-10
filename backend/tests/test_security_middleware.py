import os

# Configure test-time security settings before importing app.
os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app


def test_public_health_endpoint_accessible_without_key():
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200


def test_protected_endpoint_requires_api_key():
    client = TestClient(app)
    response = client.get("/api/patients/")
    assert response.status_code == 401


def test_protected_endpoint_accepts_valid_api_key():
    client = TestClient(app)
    response = client.get("/api/patients/", headers={"x-api-key": "test-secret"})
    assert response.status_code in (200, 422)
