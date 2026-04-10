"""Tests for the OCR/Documents router — non-AI endpoints."""
import os

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


def test_list_documents_empty():
    res = client.get("/api/ocr/documents", headers=HEADERS)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_get_nonexistent_document():
    res = client.get("/api/ocr/documents/99999", headers=HEADERS)
    assert res.status_code == 404


def test_delete_nonexistent_document():
    """OCR delete always returns 200 (idempotent delete)."""
    res = client.delete("/api/ocr/documents/99999", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"


def test_scan_no_file():
    """POST /api/ocr/scan with no file should fail."""
    res = client.post("/api/ocr/scan", headers=HEADERS)
    assert res.status_code == 422


def test_scan_invalid_mime_type():
    """Upload a non-image/non-PDF file should be rejected by magic-byte validation."""
    fake_exe = b"\x4d\x5a" + b"\x00" * 100  # MZ header (exe)
    res = client.post(
        "/api/ocr/scan",
        headers=HEADERS,
        files={"file": ("test.exe", fake_exe, "application/octet-stream")},
    )
    assert res.status_code == 400


def test_scan_empty_file():
    """Upload an empty file should be rejected."""
    res = client.post(
        "/api/ocr/scan",
        headers=HEADERS,
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert res.status_code == 400


def test_download_nonexistent_document():
    res = client.get("/api/ocr/documents/99999/download", headers=HEADERS)
    assert res.status_code == 404
