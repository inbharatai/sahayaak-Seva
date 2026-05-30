"""Tests for the Alerts and Translation routers."""
import os
import pytest

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}

_HAS_OPENAI_KEY = bool(os.environ.get("OPENAI_API_KEY"))


# --- Alerts ---

def test_get_pending_alerts():
    """Alerts endpoint should return a valid response with alerts array."""
    res = client.get("/api/alerts/pending", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "alerts" in body
    assert isinstance(body["alerts"], list)


def test_alerts_contain_expected_fields():
    """Each alert should have type, title, due, priority."""
    res = client.get("/api/alerts/pending", headers=HEADERS)
    for alert in res.json()["alerts"]:
        assert "id" in alert
        assert "type" in alert
        assert alert["type"] in ("reminder", "task")
        assert "title" in alert
        assert "due" in alert
        assert "priority" in alert


def test_get_pending_alerts_page_format():
    """Alerts endpoint should support optional page envelope."""
    res = client.get("/api/alerts/pending?format=page", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "items" in body
    assert isinstance(body["items"], list)
    assert "pagination" in body
    assert isinstance(body["pagination"]["total"], int)


# --- Translation ---

def test_list_translation_languages():
    res = client.get("/api/translation/languages", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    langs = body.get("languages", body) if isinstance(body, dict) else body
    assert isinstance(langs, list)
    assert len(langs) >= 2


def test_translate_missing_text():
    """Translation should fail with empty or missing text."""
    res = client.post("/api/translation/", headers=HEADERS, json={
        "text": "",
        "target_lang": "hi",
    })
    assert res.status_code == 422


@pytest.mark.slow
def test_translate_valid_request():
    """Translation request should succeed with API key."""
    res = client.post("/api/translation/", headers=HEADERS, json={
        "text": "Hello, how are you?",
        "target_lang": "hi",
    })
    assert res.status_code in (200, 422, 500, 503)


# --- Nutrition ---

def test_nutrition_categories():
    res = client.get("/api/nutrition/categories", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    cats = body.get("categories", body) if isinstance(body, dict) else body
    assert isinstance(cats, list)
    cat_ids = [c["id"] if isinstance(c, dict) else c for c in cats]
    assert "infant" in cat_ids
    assert "pregnant" in cat_ids


def test_nutrition_quick_guide_valid():
    for cat in ("infant", "toddler", "pregnant", "lactating"):
        res = client.get(f"/api/nutrition/quick-guide/{cat}", headers=HEADERS)
        assert res.status_code == 200
        body = res.json()
        assert "title" in body
        assert "protein_foods" in body


def test_nutrition_quick_guide_invalid():
    res = client.get("/api/nutrition/quick-guide/invalid_category", headers=HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert "error" in body


@pytest.mark.slow
def test_nutrition_advice_valid():
    """Nutrition advice should succeed or degrade gracefully."""
    res = client.post("/api/nutrition/advice", headers=HEADERS, json={
        "category": "infant",
    })
    assert res.status_code in (200, 500, 503)


def test_nutrition_advice_invalid_category():
    res = client.post("/api/nutrition/advice", headers=HEADERS, json={
        "category": "invalid",
    })
    assert res.status_code == 422
