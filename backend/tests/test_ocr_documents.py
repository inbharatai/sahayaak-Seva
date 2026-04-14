"""Tests for the OCR/Documents router — rejection guards, CRUD, and AI-assist paths."""
import os
from unittest.mock import patch

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}

# Minimal valid JPEG (passes magic-byte check: starts with \xff\xd8\xff)
MINIMAL_JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 50 + b"\xff\xd9"

# Canned AI vision result used everywhere we need scan to succeed
_MOCK_VISION = {
    "success": True,
    "analysis": {
        "document_type": "Health Record",
        "language": "English",
        "main_subject": "Vaccination card",
        "readable_text": "Patient: Test User",
        "summary": "A vaccination health record.",
        "action_for_worker": "Update immunisation log.",
    },
}


def _scan_doc(filename="test.jpg", category=None, mock_vision=None):
    """Helper: POST a minimal JPEG to /api/ocr/scan with mocked AI. Returns response body."""
    data = {}
    if category:
        data["category"] = category
    with patch("routers.ocr.analyze_image_with_vision", return_value=mock_vision or _MOCK_VISION):
        res = client.post(
            "/api/ocr/scan",
            headers=HEADERS,
            files={"file": (filename, MINIMAL_JPEG, "image/jpeg")},
            data=data,
        )
    assert res.status_code == 200, res.text
    return res.json()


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


# ── Scan: valid paths ──────────────────────────────────────────────────────────

def test_scan_valid_jpeg():
    """Valid JPEG (AI mocked) → document is saved and response is complete."""
    doc = _scan_doc()
    assert doc["id"] > 0
    assert doc["file_type"] == "image/jpeg"
    assert "download_url" in doc
    assert doc["download_url"].endswith(f"/download")


def test_scan_respects_category():
    """Category query param is stored in the document record."""
    doc = _scan_doc(category="health_record")
    assert doc["category"] == "health_record"


def test_scan_large_file_rejected():
    """Files exceeding 15 MB are rejected — either by the route (400) or Starlette (413)."""
    oversized = b"\xff\xd8\xff\xe0" + b"\x00" * (15 * 1024 * 1024 + 1)
    res = client.post(
        "/api/ocr/scan",
        headers=HEADERS,
        files={"file": ("big.jpg", oversized, "image/jpeg")},
    )
    assert res.status_code in (400, 413)


# ── Document CRUD ──────────────────────────────────────────────────────────────

def test_list_documents_nonempty():
    """After scanning, the document list is non-empty and contains the new record."""
    doc = _scan_doc()
    res = client.get("/api/ocr/documents", headers=HEADERS)
    assert res.status_code == 200
    ids = [d["id"] for d in res.json()]
    assert doc["id"] in ids


def test_get_existing_document():
    """GET /documents/{id} returns the correct record with a download_url."""
    doc = _scan_doc()
    res = client.get(f"/api/ocr/documents/{doc['id']}", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert body["id"] == doc["id"]
    assert "download_url" in body


def test_download_existing_document():
    """Download endpoint streams the stored file bytes."""
    doc = _scan_doc()
    res = client.get(f"/api/ocr/documents/{doc['id']}/download", headers=HEADERS)
    assert res.status_code == 200
    assert len(res.content) > 0


def test_delete_existing_document():
    """Deleting an existing document removes it from the database."""
    doc = _scan_doc()
    doc_id = doc["id"]
    del_res = client.delete(f"/api/ocr/documents/{doc_id}", headers=HEADERS)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"
    # Confirm it's gone
    get_res = client.get(f"/api/ocr/documents/{doc_id}", headers=HEADERS)
    assert get_res.status_code == 404


# ── Reanalyze ──────────────────────────────────────────────────────────────────

def test_reanalyze_existing_document():
    """POST /documents/{id}/analyze triggers re-analysis and updates the record."""
    doc = _scan_doc()
    doc_id = doc["id"]
    updated_mock = {
        "success": True,
        "analysis": {
            "document_type": "Aadhaar Card",
            "language": "Hindi",
            "main_subject": "Identity document",
            "readable_text": "Aadhaar: 9999 0000 1111",
            "summary": "Government ID card.",
            "action_for_worker": "Verify identity.",
        },
    }
    with patch("routers.ocr.analyze_image_with_vision", return_value=updated_mock):
        res = client.post(f"/api/ocr/documents/{doc_id}/analyze", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["id"] == doc_id


def test_update_document_analysis_marks_review_complete():
    doc = _scan_doc(category="health_record")
    assert doc["requires_review"] is False

    general_doc = _scan_doc(
        category="general",
        mock_vision={
            "success": True,
            "analysis": {
                "document_type": "Miscellaneous Document",
                "language": "English",
                "main_subject": "Unclassified record",
                "readable_text": "Loose handwritten notes.",
                "summary": "Needs manual verification.",
                "confidence": "Medium",
            },
        },
    )
    assert general_doc["requires_review"] is True
    assert "generic_category" in general_doc["review_reasons"]

    res = client.put(
        f"/api/ocr/documents/{general_doc['id']}/analysis",
        headers=HEADERS,
        json={
            "analysis": {
                "document_type": "Health Record",
                "confidence": "High",
                "readable_text": "Patient: Test User",
                "summary": "Reviewed and corrected.",
            },
            "reviewed": True,
            "edited_fields": ["summary"],
        },
    )

    assert res.status_code == 200
    body = res.json()
    assert body["requires_review"] is False
    assert body["review_reasons"] == []


def test_reanalyze_nonexistent_document():
    """Reanalyzing a document that doesn't exist returns 404."""
    res = client.post("/api/ocr/documents/99999/analyze", headers=HEADERS)
    assert res.status_code == 404


# ── AI Assist ─────────────────────────────────────────────────────────────────

def test_ai_assist_rewrite():
    """Action=rewrite returns AI-processed text."""
    with patch("utils.ai.ai_complete", return_value="Rewritten text here."):
        res = client.post(
            "/api/ocr/ai-assist",
            headers=HEADERS,
            json={"action": "rewrite", "text": "raw unpolished text"},
        )
    assert res.status_code == 200
    assert res.json()["result"] == "Rewritten text here."


def test_ai_assist_correct():
    """Action=correct returns grammar-corrected text."""
    with patch("utils.ai.ai_complete", return_value="Corrected text."):
        res = client.post(
            "/api/ocr/ai-assist",
            headers=HEADERS,
            json={"action": "correct", "text": "Text with erors and grammer issues"},
        )
    assert res.status_code == 200
    assert "result" in res.json()


def test_ai_assist_write():
    """Action=write generates a document from a prompt."""
    with patch("utils.ai.ai_complete", return_value="Generated document content."):
        res = client.post(
            "/api/ocr/ai-assist",
            headers=HEADERS,
            json={
                "action": "write",
                "text": "Reference material about vaccines",
                "prompt": "Write a short summary for a health worker",
            },
        )
    assert res.status_code == 200
    assert "result" in res.json()


def test_ai_assist_invalid_action():
    """Unknown action is rejected with HTTP 400."""
    res = client.post(
        "/api/ocr/ai-assist",
        headers=HEADERS,
        json={"action": "execute_shell", "text": "some text"},
    )
    assert res.status_code == 400


def test_ai_assist_empty_text():
    """Missing / empty text is rejected with HTTP 400."""
    res = client.post(
        "/api/ocr/ai-assist",
        headers=HEADERS,
        json={"action": "rewrite", "text": ""},
    )
    assert res.status_code == 400
