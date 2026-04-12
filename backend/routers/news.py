"""
Health News / Seva Feed router.
Returns curated health news and government scheme updates.
Uses SERPER API (if available) for live results; falls back to static feed.
"""
import os
import time
import httpx
from fastapi import APIRouter

router = APIRouter(prefix="/api/news", tags=["News"])

# ── In-memory cache ──────────────────────────────────────────────────────────
_cache: dict[str, tuple[float, dict]] = {}
_CACHE_TTL = 1800  # 30 minutes


NEWS_CATEGORIES = [
    {"id": "all", "label": "All Topics"},
    {"id": "maternal_health", "label": "Maternal Health"},
    {"id": "child_nutrition", "label": "Child Nutrition"},
    {"id": "immunisation", "label": "Immunisation"},
    {"id": "government_schemes", "label": "Government Schemes"},
    {"id": "community_health", "label": "Community Health"},
    {"id": "disease_alerts", "label": "Disease Alerts"},
    {"id": "asha_anu", "label": "ASHA / ANM News"},
]

SEVA_CATEGORIES = [
    {"id": "all", "label": "All"},
    {"id": "training", "label": "Training & Workshops"},
    {"id": "incentives", "label": "Incentives & Payments"},
    {"id": "guidelines", "label": "New Guidelines"},
    {"id": "resources", "label": "Resources"},
]

# ── Static fallback feed ─────────────────────────────────────────────────────
_STATIC_NEWS = [
    {
        "id": "n1",
        "title": "POSHAN Abhiyaan targets 'Last Mile' anaemia reduction in 2026",
        "summary": "Ministry of Women & Child Development intensifies POSHAN drive focusing on adolescent girls in tribal districts.",
        "category": "child_nutrition",
        "source": "MoHFW",
        "date": "2026-04-01",
        "url": "https://poshanabhiyaan.gov.in",
        "tab": "news",
    },
    {
        "id": "n2",
        "title": "Mission Indradhanush intensification drive launched in 33 districts",
        "summary": "NHM launches special vaccination camps targeting under-immunised children under 2 years and pregnant women.",
        "category": "immunisation",
        "source": "NHM",
        "date": "2026-03-28",
        "url": "https://nhm.gov.in",
        "tab": "news",
    },
    {
        "id": "n3",
        "title": "PM-JAY coverage extended with new 'AB-HWC' integrated model",
        "summary": "National Health Authority links Ayushman Bharat HWCs to PM-JAY for seamless referral and coverage.",
        "category": "government_schemes",
        "source": "NHA",
        "date": "2026-03-20",
        "url": "https://pmjay.gov.in",
        "tab": "news",
    },
    {
        "id": "n4",
        "title": "New maternal mortality surveillance guidelines issued",
        "summary": "MoHFW issues revised guidelines for MDSR (Maternal Death Surveillance and Response) at block level.",
        "category": "maternal_health",
        "source": "MoHFW",
        "date": "2026-03-15",
        "url": "https://nhm.gov.in",
        "tab": "news",
    },
    {
        "id": "n5",
        "title": "ASHA workers to receive enhanced performance-based incentives under NHM 2.0",
        "summary": "Revised PBI structure announced — higher payouts for JSY, RBSK referrals and nutrition tracking.",
        "category": "asha_anu",
        "source": "NHM",
        "date": "2026-03-10",
        "url": "https://nhm.gov.in",
        "tab": "news",
    },
    {
        "id": "n6",
        "title": "National Nutrition Month 2026: Theme 'Healthy Diet, Healthy Nation'",
        "summary": "September 1–30 National Nutrition Month activities announced with district-level targets for Anganwadi workers.",
        "category": "child_nutrition",
        "source": "NIPCCM",
        "date": "2026-03-05",
        "url": "https://poshanabhiyaan.gov.in",
        "tab": "news",
    },
    {
        "id": "s1",
        "title": "New ASHA Training Module 9 released: Digital Health Tools",
        "summary": "NHM releases training PDF covering use of digital tools for beneficiary tracking, e-registration, and telemedicine.",
        "category": "training",
        "source": "NHM",
        "date": "2026-04-03",
        "url": "https://nhm.gov.in",
        "tab": "seva",
    },
    {
        "id": "s2",
        "title": "PMMVY 2.0 Seva Portal goes live — direct DBT for ASHA incentives",
        "summary": "Anganwadi workers and ASHAs can now raise PMMVY incentive claims directly from the seva portal.",
        "category": "incentives",
        "source": "WCD Ministry",
        "date": "2026-03-29",
        "url": "https://wcd.nic.in",
        "tab": "seva",
    },
    {
        "id": "s3",
        "title": "Revised ANC protocol — 8 contacts recommended by MoHFW",
        "summary": "Updated antenatal care guidelines recommend 8 contacts (up from 4) for all pregnancies effective April 2026.",
        "category": "guidelines",
        "source": "MoHFW",
        "date": "2026-03-18",
        "url": "https://nhm.gov.in",
        "tab": "seva",
    },
]


def _serper_news(query: str) -> list[dict]:
    """Attempt live news search via SERPER. Returns empty list on any failure."""
    api_key = os.getenv("SERPER_API_KEY")
    if not api_key:
        return []
    try:
        resp = httpx.post(
            "https://google.serper.dev/news",
            json={"q": query, "gl": "in", "hl": "en", "num": 8},
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            timeout=8,
        )
        if resp.status_code == 200:
            news_items = resp.json().get("news", [])
            return [
                {
                    "id": f"live-{i}",
                    "title": item.get("title", ""),
                    "summary": item.get("snippet", ""),
                    "category": "community_health",
                    "source": item.get("source", ""),
                    "date": item.get("date", ""),
                    "url": item.get("link", ""),
                    "tab": "news",
                    "live": True,
                }
                for i, item in enumerate(news_items)
                if item.get("title")
            ]
    except Exception:
        pass
    return []


# ── Routes ───────────────────────────────────────────────────────────────────


@router.get("/categories")
def get_categories(tab: str = "news"):
    """Return category list for news or seva tab."""
    if tab == "seva":
        return {"categories": SEVA_CATEGORIES, "tab": "seva"}
    return {"categories": NEWS_CATEGORIES, "tab": "news"}


@router.get("/feed")
def get_feed(
    lang: str = "en",
    state: str = "",
    category: str = "",
    tab: str = "news",
):
    """
    Return health news / seva feed.

    - tab: 'news' | 'seva'
    - category: one of the category ids (optional filter)
    - state: state name (optional, for SERPER contextualisation)
    - lang: language code (used as metadata in response)
    """
    cache_key = f"{lang}:{state}:{category}:{tab}"
    now = time.time()

    if cache_key in _cache:
        ts, cached = _cache[cache_key]
        if now - ts < _CACHE_TTL:
            return cached

    # Build feed from static + optional live
    items = [i for i in _STATIC_NEWS if i["tab"] == tab]

    # Attempt SERPER for live data (only for news tab)
    if tab == "news":
        query = "India community health ASHA NHM news 2026"
        if category and category != "all":
            query = f"India {category.replace('_', ' ')} health news 2026"
        if state:
            query = f"{state} {query}"
        live = _serper_news(query)
        items = live + items if live else items

    # Filter by category
    if category and category != "all":
        items = [i for i in items if i.get("category") == category]

    result = {
        "items": items,
        "total": len(items),
        "tab": tab,
        "lang": lang,
        "state": state,
        "category": category,
    }
    _cache[cache_key] = (now, result)
    return result


@router.delete("/cache")
def clear_cache():
    """Invalidate the in-memory news cache."""
    _cache.clear()
    return {"status": "cache cleared", "message": "News cache cleared successfully"}
