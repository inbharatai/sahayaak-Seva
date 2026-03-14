"""
Multilingual News Intelligence Router
======================================
Routes news queries based on the decision matrix:
  language → state → category → official-source priority
"""
from __future__ import annotations

import json
import hashlib
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

from pydantic import BaseModel

# ─── Native-language keyword map  (lang_code → category → [query terms]) ────
LANGUAGE_KEYWORDS: dict[str, dict[str, list[str]]] = {
    "hi": {
        "top": ["भारत समाचार", "ताजा खबर"],
        "finance": ["वित्त समाचार", "अर्थव्यवस्था"],
        "jobs": ["सरकारी नौकरी", "भर्ती"],
        "education": ["शिक्षा समाचार", "विश्वविद्यालय"],
        "schemes": ["सरकारी योजना", "लाभार्थी"],
        "notifications": ["सरकारी अधिसूचना", "सरकारी आदेश"],
        "welfare": ["कल्याण", "महिला बाल विकास"],
        "recruitment": ["सरकारी भर्ती", "रोजगार"],
    },
    "ta": {
        "top": ["இந்தியா செய்தி", "முக்கிய செய்திகள்"],
        "finance": ["நிதி செய்தி", "பொருளாதாரம்"],
        "jobs": ["அரசு வேலைவாய்ப்பு", "வேலை"],
        "education": ["கல்வி செய்திகள்", "பள்ளி கல்லூரி"],
        "schemes": ["அரசு திட்டம்"],
        "notifications": ["அரசு அறிவிப்பு"],
        "welfare": ["நலன்", "மகளிர் குழந்தை"],
        "recruitment": ["ஆட்சேர்ப்பு", "அரசு வேலை"],
    },
    "te": {
        "top": ["భారత వార్తలు", "ప్రధాన వార్తలు"],
        "finance": ["ఆర్థిక వార్తలు", "మార్కెట్"],
        "jobs": ["ప్రభుత్వ నియామకం", "ఉద్యోగాలు"],
        "education": ["విద్య వార్తలు", "పాఠశాల"],
        "schemes": ["ప్రభుత్వ పథకాలు"],
        "notifications": ["ప్రభుత్వ నోటిఫికేషన్"],
        "welfare": ["సంక్షేమం", "మహిళా శిశు"],
        "recruitment": ["నియామకాలు"],
    },
    "kn": {
        "top": ["ಭಾರತ ಸುದ್ದಿ", "ಮುಖ್ಯ ಸುದ್ದಿ"],
        "finance": ["ಆರ್ಥಿಕ ಸುದ್ದಿ"],
        "jobs": ["ಉದ್ಯೋಗ", "ಸರ್ಕಾರಿ ನೇಮಕ"],
        "education": ["ಶಿಕ್ಷಣ ಸುದ್ದಿ"],
        "schemes": ["ಸರ್ಕಾರಿ ಯೋಜನೆ"],
        "notifications": ["ಸರ್ಕಾರಿ ಅಧಿಸೂಚನೆ"],
        "welfare": ["ಕಲ್ಯಾಣ"],
        "recruitment": ["ನೇಮಕಾತಿ"],
    },
    "ml": {
        "top": ["ഇന്ത്യ വാർത്ത", "പ്രധാന വാർത്തകൾ"],
        "finance": ["സമ്പദ്‌വ്യവസ്ഥ വാർത്ത"],
        "jobs": ["സർക്കാർ നിയമനം", "ജോലി"],
        "education": ["വിദ്യാഭ്യാസം വാർത്ത"],
        "schemes": ["സർക്കാർ പദ്ധതി"],
        "notifications": ["സർക്കാർ അറിയിപ്പ്"],
        "welfare": ["ക്ഷേമം", "വനിത ശിശു"],
        "recruitment": ["നിയമനം"],
    },
    "mr": {
        "top": ["भारत बातमी", "मुख्य बातमी"],
        "finance": ["अर्थव्यवस्था बातमी"],
        "jobs": ["सरकारी भरती", "नोकरी"],
        "education": ["शिक्षण बातमी"],
        "schemes": ["सरकारी योजना"],
        "notifications": ["शासन अधिसूचना"],
        "welfare": ["कल्याण", "महिला बाल"],
        "recruitment": ["भरती"],
    },
    "gu": {
        "top": ["ભારત સમાચાર", "મહત્વના સમાચાર"],
        "finance": ["આર્થિક સમાચાર"],
        "jobs": ["સરકારી ભરતી", "નોકરી"],
        "education": ["શિક્ષણ સમાચાર"],
        "schemes": ["સરકારી યોજના"],
        "notifications": ["સરકારી જાહેરાત"],
        "welfare": ["કલ્યાણ"],
        "recruitment": ["ભરતી"],
    },
    "bn": {
        "top": ["ভারত সংবাদ", "প্রধান খবর"],
        "finance": ["অর্থনীতি সংবাদ"],
        "jobs": ["সরকারি নিয়োগ", "চাকরি"],
        "education": ["শিক্ষা সংবাদ"],
        "schemes": ["সরকারি প্রকল্প"],
        "notifications": ["সরকারি বিজ্ঞপ্তি"],
        "welfare": ["কল্যাণ", "মহিলা শিশু"],
        "recruitment": ["নিয়োগ"],
    },
    "pa": {
        "top": ["ਭਾਰਤ ਖ਼ਬਰਾਂ", "ਮੁੱਖ ਖ਼ਬਰਾਂ"],
        "finance": ["ਆਰਥਿਕ ਖ਼ਬਰਾਂ"],
        "jobs": ["ਸਰਕਾਰੀ ਭਰਤੀ", "ਨੌਕਰੀ"],
        "education": ["ਸਿੱਖਿਆ ਖ਼ਬਰਾਂ"],
        "schemes": ["ਸਰਕਾਰੀ ਯੋਜਨਾ"],
        "notifications": ["ਸਰਕਾਰੀ ਸੂਚਨਾ"],
        "welfare": ["ਭਲਾਈ"],
        "recruitment": ["ਭਰਤੀ"],
    },
    "or": {
        "top": ["ଭାରତ ଖବର", "ମୁଖ୍ୟ ଖବର"],
        "finance": ["ଅର୍ଥ ଖବର"],
        "jobs": ["ସରକାରୀ ନିଯୁକ୍ତି", "ଚାକିରି"],
        "education": ["ଶିକ୍ଷା ଖବର"],
        "schemes": ["ସରକାରୀ ଯୋଜନା"],
        "notifications": ["ସରକାରୀ ବିଜ୍ଞପ୍ତି"],
        "welfare": ["କଲ୍ୟାଣ"],
        "recruitment": ["ନିଯୁକ୍ତି"],
    },
    "as": {
        "top": ["অসম বাতৰি", "ভাৰত বাতৰি"],
        "finance": ["অৰ্থনীতি বাতৰি"],
        "jobs": ["চৰকাৰী নিয়োগ", "চাকৰি"],
        "education": ["শিক্ষা বাতৰি"],
        "schemes": ["চৰকাৰী আঁচনি"],
        "notifications": ["চৰকাৰী জাননী"],
        "welfare": ["কল্যাণ", "মহিলা শিশু"],
        "recruitment": ["নিয়োগ"],
    },
    "ur": {
        "top": ["ہندوستان خبریں", "اہم خبریں"],
        "finance": ["معاشیات خبریں"],
        "jobs": ["سرکاری بھرتی", "ملازمت"],
        "education": ["تعلیم خبریں"],
        "schemes": ["سرکاری اسکیم"],
        "notifications": ["سرکاری اعلان"],
        "welfare": ["فلاح"],
        "recruitment": ["بھرتی"],
    },
    "en": {
        "top": ["India top news", "India latest"],
        "finance": ["India finance economy latest"],
        "jobs": ["India government jobs latest"],
        "education": ["India education news latest"],
        "schemes": ["India welfare scheme latest"],
        "notifications": ["India government notification official"],
        "welfare": ["India welfare women children latest"],
        "recruitment": ["India government recruitment latest"],
    },
}

# Category labels used in English queries
CATEGORY_EN: dict[str, str] = {
    "top": "India latest news",
    "finance": "India finance economy",
    "jobs": "India government jobs recruitment",
    "education": "India education UGC university",
    "schemes": "India welfare government scheme",
    "notifications": "India government official notification",
    "welfare": "India women children welfare ICDS",
    "recruitment": "India government recruitment NCS",
}

# Official domain scoring registry
OFFICIAL_DOMAIN_SCORES: dict[str, float] = {
    "pib.gov.in": 10.0,
    "india.gov.in": 10.0,
    "education.gov.in": 9.0,
    "mhrd.gov.in": 9.0,
    "ugc.gov.in": 9.0,
    "rbi.org.in": 9.0,
    "labour.gov.in": 9.0,
    "nhm.gov.in": 9.0,
    "wcd.nic.in": 9.0,
    "icds-wcd.nic.in": 9.0,
    "newsonair.gov.in": 9.0,
    "poshantracker.in": 8.0,
    "ddnews.gov.in": 8.0,
    "ncs.gov.in": 8.0,
    "aicte-india.org": 8.0,
    "pmkvyofficial.org": 7.0,
}

# News On Air regional signals per language code
NEWS_ON_AIR_REGIONS: dict[str, str] = {
    "as": "Guwahati Assamese",
    "ta": "Chennai Tamil",
    "te": "Hyderabad Telugu",
    "kn": "Bangalore Kannada",
    "ml": "Thiruvananthapuram Malayalam",
    "mr": "Mumbai Marathi",
    "gu": "Ahmedabad Gujarati",
    "bn": "Kolkata Bengali",
    "or": "Bhubaneswar Odia",
    "pa": "Jalandhar Punjabi",
    "hi": "Delhi Hindi",
    "ur": "Lucknow Urdu",
}


# ─── Data Model ───────────────────────────────────────────────────────────────

class NewsCard(BaseModel):
    id: str
    title_original: str
    snippet_original: str
    source_name: str
    source_url: str
    source_type: str          # official | broadcaster | media
    language_original: str
    language_display: str
    state_relevance: str      # state name or "India"
    india_relevance: bool
    category: str
    tab: str
    published_at: Optional[str]
    is_translated_summary: bool
    official_score: float
    locality_score: float
    trust_score: float
    badges: list[str]
    image_url: Optional[str]


# ─── Domain helpers ───────────────────────────────────────────────────────────

def _get_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().lstrip("www.")
    except Exception:
        return ""


def _official_score(domain: str) -> float:
    """Look up domain in the scoring registry; fall back to *.gov.in heuristic."""
    score = OFFICIAL_DOMAIN_SCORES.get(domain, 0.0)
    if score:
        return score
    if domain.endswith(".gov.in") or domain.endswith(".nic.in"):
        return 7.0
    if ".gov." in domain:
        return 6.0
    return 0.0


def _source_type(domain: str, official_score: float) -> str:
    if official_score >= 7.0:
        return "official"
    if domain in ("newsonair.gov.in", "ddnews.gov.in", "airindia.in"):
        return "broadcaster"
    return "media"


# ─── Query builder ────────────────────────────────────────────────────────────

def build_queries(lang: str, state: str, category: str, tab: str) -> list[str]:
    """Return 4–5 Serper query strings in priority order."""
    cat_en = CATEGORY_EN.get(category, "India news")
    native_kws = LANGUAGE_KEYWORDS.get(lang, {}).get(category, [])
    queries: list[str] = []

    # 1. Official-site English query (+ state if given)
    state_part = f" {state}" if state else ""
    queries.append(f"site:gov.in OR site:nic.in {cat_en}{state_part}")

    # 2. Native-language query (first two native keywords)
    if native_kws:
        native_q = " ".join(native_kws[:2])
        if state:
            native_q = f"{native_q} {state}"
        queries.append(native_q)

    # 3. News On Air regional bulletin query
    noa_region = NEWS_ON_AIR_REGIONS.get(lang)
    if noa_region:
        queries.append(f"site:newsonair.gov.in {noa_region}")

    # 4. English + state query
    if state:
        queries.append(f"{state} {cat_en} latest official")

    # 5. Broad India fallback
    queries.append(f"{cat_en} India latest")
    return queries


def build_fallback_queries(lang: str, state: str, category: str) -> list[str]:
    """Fallback ladder: drop state requirement, then drop language."""
    cat_en = CATEGORY_EN.get(category, "India news")
    queries: list[str] = []

    # lang + India (no state)
    native_kws = LANGUAGE_KEYWORDS.get(lang, {}).get(category, [])
    if native_kws:
        queries.append(" ".join(native_kws[:2]))

    # English + state + category  
    if state:
        queries.append(f"{state} {cat_en}")

    # Official India-wide
    queries.append(f"site:gov.in OR site:pib.gov.in {cat_en}")

    # PIB broad
    queries.append(f"pib.gov.in {cat_en}")

    return queries


# ─── Scoring ─────────────────────────────────────────────────────────────────

def score_card(item: dict, lang: str, state: str, category: str) -> float:
    """
    score = official×3.0 + lang_match×2.0 + state_match×2.0
            + freshness×1.5 + cat_match×1.5 + national×0.5
    """
    domain = _get_domain(item.get("link", ""))
    title = (item.get("title", "") or "").lower()
    snippet = (item.get("snippet", "") or "").lower()
    text = title + " " + snippet

    # Official score
    off = _official_score(domain)
    official = min(off / 10.0, 1.0) * 3.0

    # Language keyword match
    native_kws = LANGUAGE_KEYWORDS.get(lang, {}).get(category, [])
    lang_hits = sum(1 for kw in native_kws if kw.lower() in text)
    lang_match = min(lang_hits / max(len(native_kws), 1), 1.0) * 2.0

    # State match
    state_lower = (state or "").lower()
    state_match = 0.0
    if state_lower:
        link_lower = item.get("link", "").lower()
        if state_lower in text or state_lower in link_lower:
            state_match = 2.0
        # Bonus: state domain (e.g., assam.gov.in)
        state_slug = state_lower.replace(" ", "")
        if state_slug in domain:
            state_match = min(state_match + 1.0, 2.0)

    # Freshness: reward same-day / this-week results
    freshness = 0.0
    date_str = item.get("date", "")
    if date_str:
        try:
            now = datetime.now(timezone.utc)
            # Serper returns relative strings like "2 hours ago", "1 day ago", "3 days ago"
            date_lower = date_str.lower()
            if "hour" in date_lower or "minute" in date_lower:
                freshness = 1.5
            elif "1 day" in date_lower or "yesterday" in date_lower:
                freshness = 1.2
            elif "day" in date_lower:
                # e.g., "3 days ago"
                try:
                    n = int(date_lower.split(" day")[0].strip().split()[-1])
                    freshness = max(1.5 - n * 0.15, 0.0)
                except (ValueError, IndexError):
                    freshness = 0.5
            elif "week" in date_lower:
                freshness = 0.3
        except Exception:
            pass

    # Category keyword match (English)
    cat_kws = CATEGORY_EN.get(category, "").lower().split()
    cat_hits = sum(1 for kw in cat_kws if kw in text)
    cat_match = min(cat_hits / max(len(cat_kws), 1), 1.0) * 1.5

    # National relevance boost
    national = 0.5 if ("india" in text or ".gov.in" in item.get("link", "")) else 0.0

    return official + lang_match + state_match + freshness + cat_match + national


# ─── Card builder ─────────────────────────────────────────────────────────────

def build_card(item: dict, lang: str, state: str, category: str, tab: str) -> NewsCard:
    domain = _get_domain(item.get("link", ""))
    off_score = _official_score(domain)
    src_type = _source_type(domain, off_score)
    title = item.get("title", "") or ""
    snippet = item.get("snippet", "") or ""
    text_lower = (title + " " + snippet).lower()

    # Badges
    badges: list[str] = []
    if src_type == "official":
        badges.append("Official")
    elif src_type == "broadcaster":
        badges.append("Public Broadcaster")

    state_lower = (state or "").lower()
    if state_lower and (state_lower in text_lower or state_lower in item.get("link", "").lower()):
        badges.append(state)
    else:
        badges.append("India")

    # Breaking heuristic: very fresh + short title
    date_str = item.get("date", "")
    if date_str and ("hour" in date_str.lower() or "minute" in date_str.lower()):
        badges.append("Breaking")

    tab_badge_map = {
        "seva": "Policy",
        "news": None,
    }
    if tab_badge_map.get(tab):
        badges.append(tab_badge_map[tab])

    # Category badge for seva tab
    if tab == "seva":
        cat_labels = {
            "schemes": "Scheme",
            "notifications": "Notification",
            "welfare": "Welfare",
            "recruitment": "Recruitment",
        }
        if category in cat_labels:
            badges.append(cat_labels[category])

    # Locality score: how local is this to the requested state
    locality = 0.0
    if state_lower and (state_lower in text_lower or state_lower in item.get("link", "").lower()):
        locality = 1.0

    uid = hashlib.md5(item.get("link", title).encode()).hexdigest()[:12]

    return NewsCard(
        id=uid,
        title_original=title,
        snippet_original=snippet,
        source_name=item.get("source", domain),
        source_url=item.get("link", ""),
        source_type=src_type,
        language_original=lang if lang != "en" else "en",
        language_display=lang,
        state_relevance=state if (state_lower and state_lower in text_lower) else "India",
        india_relevance=True,
        category=category,
        tab=tab,
        published_at=item.get("date", ""),
        is_translated_summary=False,
        official_score=off_score,
        locality_score=locality,
        trust_score=min(off_score / 10.0 + locality * 0.5, 1.0),
        badges=badges,
        image_url=item.get("image_url") or None,
    )


# ─── Cache helpers ────────────────────────────────────────────────────────────

_CACHE_TTL_SECONDS = 30 * 60  # 30 minutes


def _get_cache(cache_key: str) -> Optional[str]:
    from database import get_db
    with get_db() as conn:
        row = conn.execute(
            "SELECT data, fetched_at FROM news_cache WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
        if not row:
            return None
        try:
            fetched = datetime.fromisoformat(str(row["fetched_at"]))
            # Make naive datetime UTC-aware for comparison
            if fetched.tzinfo is None:
                fetched = fetched.replace(tzinfo=timezone.utc)
            age = (datetime.now(timezone.utc) - fetched).total_seconds()
            if age < _CACHE_TTL_SECONDS:
                return row["data"]
        except Exception:
            pass
        return None


def _set_cache(cache_key: str, data: str) -> None:
    from database import get_db
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO news_cache (cache_key, data, fetched_at) "
            "VALUES (?, ?, datetime('now'))",
            (cache_key, data),
        )


def clear_cache() -> int:
    from database import get_db
    with get_db() as conn:
        result = conn.execute("DELETE FROM news_cache")
        return result.rowcount


# ─── Main entry point ────────────────────────────────────────────────────────

def fetch_feed(
    lang: str,
    state: str,
    category: str,
    tab: str,
    limit: int = 20,
) -> dict:
    """
    Fetch, score, and return a ranked news feed.
    Checks SQLite cache first (30-min TTL).
    """
    from utils.ai import serper_news_search  # local import to avoid circular

    lang = lang or "en"
    state = state or ""
    category = category or "top"
    tab = tab or "news"

    cache_key = hashlib.sha256(f"{lang}:{state}:{category}:{tab}".encode()).hexdigest()[:32]
    cached = _get_cache(cache_key)
    if cached:
        try:
            data = json.loads(cached)
            data.setdefault("meta", {})["cached"] = True
            return data
        except Exception:
            pass  # corrupt cache — re-fetch

    # Build and run queries
    queries = build_queries(lang, state, category, tab)
    raw_items = serper_news_search(queries, limit=limit * 2)

    # Deduplicate
    seen: set[str] = set()
    deduped: list[dict] = []
    for item in raw_items:
        url = item.get("link", "")
        if url and url not in seen:
            seen.add(url)
            deduped.append(item)

    # Score and sort
    scored = sorted(
        ((score_card(item, lang, state, category), item) for item in deduped),
        key=lambda x: x[0],
        reverse=True,
    )

    # Fallback ladder if too few results
    fallback_note: Optional[str] = None
    if len(scored) < 5:
        fallback_queries = build_fallback_queries(lang, state, category)
        fallback_raw = serper_news_search(fallback_queries, limit=20)
        for item in fallback_raw:
            url = item.get("link", "")
            if url and url not in seen:
                seen.add(url)
                scored.append((score_card(item, lang, state, category) * 0.8, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        lang_label = lang.upper()
        fallback_note = (
            f"Limited {lang_label} sources — showing verified India-wide updates"
        )

    # Build final cards
    cards = [
        build_card(item, lang, state, category, tab).model_dump()
        for _, item in scored[:limit]
    ]

    result: dict = {
        "cards": cards,
        "meta": {
            "lang": lang,
            "state": state or "All India",
            "category": category,
            "tab": tab,
            "total": len(cards),
            "fallback_used": fallback_note is not None,
            "fallback_note": fallback_note,
            "queries_used": queries,
            "cached": False,
        },
    }

    if cards:  # only cache non-empty responses
        _set_cache(cache_key, json.dumps(result))

    return result
