"""
Tests for schemes and news endpoints.
Also verifies direct /api/children and /api/mothers POST don't crash (FK fix validation).
"""
import os
os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
H = {"x-api-key": "test-secret"}


# ── Schemes ─────────────────────────────────────────────────────────────────

def test_schemes_list_returns_schemes():
    res = client.get("/api/schemes/list", headers=H)
    assert res.status_code == 200
    body = res.json()
    assert "schemes" in body
    assert "total" in body
    assert body["total"] > 0
    assert len(body["schemes"]) > 0


def test_schemes_list_has_required_fields():
    res = client.get("/api/schemes/list", headers=H)
    schemes = res.json()["schemes"]
    for s in schemes:
        assert "id" in s
        assert "name" in s
        assert "category" in s
        assert "benefit" in s
        assert "eligibility" in s


def test_schemes_info_post_valid():
    res = client.post("/api/schemes/info", headers=H, json={"query": "PMJAY", "language": "en"})
    assert res.status_code == 200
    body = res.json()
    assert "answer" in body
    assert "query" in body
    assert len(body["answer"]) > 0


def test_schemes_info_post_empty_query():
    res = client.post("/api/schemes/info", headers=H, json={"query": "", "language": "en"})
    assert res.status_code == 400


def test_schemes_info_post_hindi():
    res = client.post("/api/schemes/info", headers=H, json={"query": "JSY scheme", "language": "hi"})
    assert res.status_code == 200
    assert res.json()["language"] == "hi"


def test_schemes_info_by_id_valid():
    res = client.get("/api/schemes/info/pmjay", headers=H)
    assert res.status_code == 200
    body = res.json()
    assert body["id"] == "pmjay"


def test_schemes_info_by_id_not_found():
    res = client.get("/api/schemes/info/nonexistent_scheme_xyz", headers=H)
    assert res.status_code == 404


def test_schemes_list_coverage():
    """Verify key government schemes are present."""
    res = client.get("/api/schemes/list", headers=H)
    ids = {s["id"] for s in res.json()["schemes"]}
    for expected_id in ("pmjay", "jsy", "jssk", "pmmvy", "rbsk", "poshan", "niramayam"):
        assert expected_id in ids, f"Missing scheme: {expected_id}"


# ── News ─────────────────────────────────────────────────────────────────────

def test_news_categories_returns_list():
    res = client.get("/api/news/categories", headers=H)
    assert res.status_code == 200
    body = res.json()
    assert "categories" in body
    assert len(body["categories"]) > 0


def test_news_categories_have_fields():
    res = client.get("/api/news/categories", headers=H)
    for cat in res.json()["categories"]:
        assert "id" in cat
        assert "label" in cat


def test_news_categories_seva_tab():
    res = client.get("/api/news/categories?tab=seva", headers=H)
    assert res.status_code == 200
    assert res.json()["tab"] == "seva"


def test_news_feed_returns_items():
    res = client.get("/api/news/feed", headers=H)
    assert res.status_code == 200
    body = res.json()
    assert "items" in body
    assert "total" in body
    assert body["total"] >= 0


def test_news_feed_language_param():
    res = client.get("/api/news/feed?lang=hi", headers=H)
    assert res.status_code == 200
    assert res.json()["lang"] == "hi"


def test_news_feed_category_filter():
    res = client.get("/api/news/feed?category=maternal_health", headers=H)
    assert res.status_code == 200
    body = res.json()
    # All items (if any) should match the category
    for item in body["items"]:
        assert item.get("category") == "maternal_health"


def test_news_feed_seva_tab():
    res = client.get("/api/news/feed?tab=seva", headers=H)
    assert res.status_code == 200
    body = res.json()
    assert body["tab"] == "seva"
    for item in body["items"]:
        assert item.get("tab") == "seva"


def test_news_feed_is_cached():
    """Two identical requests should return the same data (cache hit)."""
    res1 = client.get("/api/news/feed?lang=en&category=immunisation", headers=H)
    res2 = client.get("/api/news/feed?lang=en&category=immunisation", headers=H)
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res1.json() == res2.json()


def test_news_cache_clear():
    res = client.delete("/api/news/cache", headers=H)
    assert res.status_code == 200
    assert "cleared" in res.json()["status"].lower()


# ── Translation languages completeness ──────────────────────────────────────

def test_translation_languages_all_12():
    res = client.get("/api/translation/languages", headers=H)
    assert res.status_code == 200
    langs = res.json()["languages"]
    codes = {l["code"] for l in langs}
    # All 12 languages must be present
    required = {"en", "hi", "bn", "ta", "te", "mr", "gu", "kn", "ml", "pa", "as", "or"}
    missing = required - codes
    assert not missing, f"Missing language codes: {missing}"


def test_translation_languages_have_names():
    res = client.get("/api/translation/languages", headers=H)
    for lang in res.json()["languages"]:
        assert "code" in lang
        assert "name" in lang
        assert len(lang["name"]) > 0


# ── Legacy children/mothers routes — FK fix verification ────────────────────

def test_direct_children_route_get():
    """Legacy GET /api/children/ should return a list."""
    res = client.get("/api/children/", headers=H)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_direct_children_route_post_no_fk_crash():
    """Legacy POST /api/children/ must succeed without FK constraint errors."""
    payload = {
        "name": "FK Test Child",
        "age_months": 18,
        "weight": 10.5,
        "height": 79.0,
        "gender": "male",
        "guardian_name": "FK Test Parent",
        "guardian_phone": "9123456789",
    }
    res = client.post("/api/children/", headers=H, json=payload)
    assert res.status_code == 200, f"Children POST failed: {res.text}"
    body = res.json()
    assert body["name"] == "FK Test Child"
    assert body["classification"] is not None


def test_direct_mothers_route_get():
    """Legacy GET /api/mothers/ should return a list."""
    res = client.get("/api/mothers/", headers=H)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_direct_mothers_route_post_no_fk_crash():
    """Legacy POST /api/mothers/ must succeed without FK constraint errors."""
    payload = {
        "name": "FK Test Mother",
        "age": 28,
        "phone": "9876543210",
        "address": "Village Test",
        "health_notes": "No known issues",
        "num_children": 1,
    }
    res = client.post("/api/mothers/", headers=H, json=payload)
    assert res.status_code == 200, f"Mothers POST failed: {res.text}"
    body = res.json()
    assert body["name"] == "FK Test Mother"
    assert body["risk_level"] in ("normal", "moderate", "high")


def test_children_stats_summary():
    res = client.get("/api/children/stats/summary", headers=H)
    assert res.status_code == 200
    body = res.json()
    assert "total" in body
    assert "normal" in body


def test_mothers_stats_summary():
    res = client.get("/api/mothers/stats/summary", headers=H)
    assert res.status_code == 200
    body = res.json()
    assert "total" in body
    assert "high_risk" in body


def test_mothers_alerts_all():
    res = client.get("/api/mothers/alerts/all", headers=H)
    assert res.status_code == 200
    body = res.json()
    assert "alerts" in body
    assert "count" in body
    assert isinstance(body["alerts"], list)


# ── Offline sync — extended endpoints ───────────────────────────────────────

def test_sync_note_offline():
    res = client.post("/api/sync", headers=H, json={
        "items": [{
            "endpoint": "/api/notes/",
            "payload": {"title": "Sync Test Note", "content": "Content from offline sync", "category": "general"}
        }]
    })
    assert res.status_code == 200
    body = res.json()
    assert body["synced"] == 1
    assert body["results"][0]["status"] == "synced"


def test_sync_reminder_offline():
    res = client.post("/api/sync", headers=H, json={
        "items": [{
            "endpoint": "/api/notes/reminders",
            "payload": {"title": "Sync Reminder", "due_date": "2026-12-31T10:00:00", "category": "visit"}
        }]
    })
    assert res.status_code == 200
    body = res.json()
    assert body["synced"] == 1
    assert body["results"][0]["status"] == "synced"


def test_sync_visit_offline():
    res = client.post("/api/sync", headers=H, json={
        "items": [{
            "endpoint": "/api/reports/visits",
            "payload": {"visit_type": "home_visit", "visit_date": "2026-04-12", "worker_name": "ASHA Worker"}
        }]
    })
    assert res.status_code == 200
    body = res.json()
    assert body["synced"] == 1


def test_sync_unsupported_endpoint():
    res = client.post("/api/sync", headers=H, json={
        "items": [{"endpoint": "/api/unknown/endpoint", "payload": {}}]
    })
    assert res.status_code == 200
    body = res.json()
    assert body["synced"] == 0
    assert "error" in body["results"][0]


def test_sync_mixed_batch():
    res = client.post("/api/sync", headers=H, json={
        "items": [
            {"endpoint": "/api/patients/", "payload": {"type": "adult", "name": "Sync Patient", "gender": "female"}},
            {"endpoint": "/api/notes/", "payload": {"title": "Sync Note 2", "content": "Batch sync content"}},
            {"endpoint": "/api/unknown/x", "payload": {}},
        ]
    })
    assert res.status_code == 200
    body = res.json()
    assert body["synced"] == 2
    assert len(body["results"]) == 3


def test_sync_max_batch_size():
    """Syncing > 100 items should be capped at 100."""
    items = [{"endpoint": "/api/notes/", "payload": {"title": f"Item {i}", "content": "c"}} for i in range(110)]
    res = client.post("/api/sync", headers=H, json={"items": items})
    assert res.status_code == 200
    # Only 100 items processed (our cap), so at most 100 synced
    assert res.json()["synced"] <= 100


# ── Dashboard stats — verify includes legacy table counts ───────────────────

def test_dashboard_stats_structure():
    res = client.get("/api/reports/dashboard/stats", headers=H)
    assert res.status_code == 200
    body = res.json()
    assert "children_count" in body
    assert "mothers_count" in body
    assert "visits_count" in body
    assert "reports_count" in body
    assert "documents_count" in body
    assert "notes_count" in body
    assert "recent_visits" in body
    assert isinstance(body["recent_visits"], list)
