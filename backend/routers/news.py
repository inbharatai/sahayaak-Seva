from fastapi import APIRouter, Query
from utils.news_router import fetch_feed, clear_cache

router = APIRouter(prefix="/api/news", tags=["news"])

NEWS_CATEGORIES = ["top", "finance", "jobs", "education"]
SEVA_CATEGORIES = ["schemes", "notifications", "welfare", "recruitment"]


@router.get("/feed")
def get_feed(
    lang: str = Query(default="en", max_length=5),
    state: str = Query(default="", max_length=100),
    category: str = Query(default="top", max_length=30),
    tab: str = Query(default="news", max_length=10),
    limit: int = Query(default=20, ge=5, le=50),
):
    # Validate category against active tab
    valid_cats = SEVA_CATEGORIES if tab == "seva" else NEWS_CATEGORIES
    if category not in valid_cats:
        category = valid_cats[0]
    return fetch_feed(lang=lang, state=state, category=category, tab=tab, limit=limit)


@router.get("/categories")
def get_categories(tab: str = Query(default="news", max_length=10)):
    if tab == "seva":
        return {"tab": "seva", "categories": SEVA_CATEGORIES}
    return {"tab": "news", "categories": NEWS_CATEGORIES}


@router.delete("/cache")
def bust_cache():
    deleted = clear_cache()
    return {"deleted": deleted}
