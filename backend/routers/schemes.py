"""
Government Health Schemes router.
Provides a curated list of Indian government health schemes
and AI-powered Q&A using GPT (or static fallback when key absent).
"""
import os
import json
import time
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from utils.ai import ai_complete, _sanitize_external
from utils.audit import log_action

router = APIRouter(prefix="/api/schemes", tags=["Schemes"])

# ── Static scheme catalogue ─────────────────────────────────────────────────
_SCHEMES = [
    {
        "id": "pmjay",
        "name": "Pradhan Mantri Jan Arogya Yojana (PM-JAY / Ayushman Bharat)",
        "category": "health_insurance",
        "target": "BPL families",
        "benefit": "Health cover up to ₹5 lakh per family per year for secondary and tertiary hospitalisation",
        "eligibility": "Families identified under SECC 2011 database; auto-enrolled — no application needed",
        "website": "https://pmjay.gov.in",
    },
    {
        "id": "jssk",
        "name": "Janani Shishu Suraksha Karyakram (JSSK)",
        "category": "maternal_child",
        "target": "Pregnant women and sick newborns",
        "benefit": "Free delivery, caesarean, drugs, diagnostics, blood, diet, transport for mother and newborn up to 30 days",
        "eligibility": "All pregnant women delivering in government health facilities",
        "website": "https://nhm.gov.in/index1.php?lang=1&level=3&sublinkid=841&lid=309",
    },
    {
        "id": "jsy",
        "name": "Janani Suraksha Yojana (JSY)",
        "category": "maternal_child",
        "target": "Pregnant women (especially in low-performing states)",
        "benefit": "Cash incentive to mother and ASHA for institutional delivery; ₹600–₹1400 depending on rural/urban and state",
        "eligibility": "BPL pregnant women aged 19+; all pregnancies in LPS states",
        "website": "https://nhm.gov.in/index1.php?lang=1&level=3&sublinkid=842&lid=309",
    },
    {
        "id": "pmmvy",
        "name": "Pradhan Mantri Matru Vandana Yojana (PMMVY)",
        "category": "maternal_child",
        "target": "Pregnant and lactating women",
        "benefit": "₹5,000 cash incentive in 3 instalments for first live birth; second child if girl also covered (₹6,000)",
        "eligibility": "Women 19+ years for first pregnancy; registered at Anganwadi/health facility",
        "website": "https://wcd.nic.in/schemes/pradhan-mantri-matru-vandana-yojana",
    },
    {
        "id": "rbsk",
        "name": "Rashtriya Bal Swasthya Karyakram (RBSK)",
        "category": "child_health",
        "target": "Children 0–18 years",
        "benefit": "Free screening and treatment for 4 D's: Defects at birth, Deficiencies, Diseases, Developmental delays",
        "eligibility": "All children 0–18 years; screening at Anganwadis, government schools",
        "website": "https://rbsk.gov.in",
    },
    {
        "id": "poshan",
        "name": "POSHAN Abhiyaan (PM's Overarching Scheme for Holistic Nourishment)",
        "category": "nutrition",
        "target": "Children under 6, pregnant/lactating women, adolescent girls",
        "benefit": "Nutrition supplementation, behaviour change communication, convergence of nutrition services; target to reduce stunting/wasting",
        "eligibility": "All beneficiaries registered at Anganwadi centres",
        "website": "https://poshanabhiyaan.gov.in",
    },
    {
        "id": "mid_day_meal",
        "name": "PM POSHAN (Mid-Day Meal Scheme)",
        "category": "nutrition",
        "target": "School children Classes 1–8 in government/aided schools",
        "benefit": "Hot cooked nutritious meal on all school days",
        "eligibility": "All enrolled children in government schools",
        "website": "https://pmposhan.education.gov.in",
    },
    {
        "id": "nfsa",
        "name": "National Food Security Act (NFSA) / PDS",
        "category": "food_security",
        "target": "BPL families",
        "benefit": "Subsidised foodgrains — 5 kg per person per month at ₹1–3/kg through ration card",
        "eligibility": "Families with valid ration card under state PDS",
        "website": "https://dfpd.gov.in",
    },
    {
        "id": "pm_surakshit_matritva",
        "name": "Pradhan Mantri Surakshit Matritva Abhiyan (PMSMA)",
        "category": "maternal_child",
        "target": "Pregnant women",
        "benefit": "Free ANC on 9th of every month at government health facilities; specialist check-up",
        "eligibility": "All pregnant women; especially those in 2nd/3rd trimester",
        "website": "https://pmsma.nhp.gov.in",
    },
    {
        "id": "niramayam",
        "name": "Mission Indradhanush / Intensified Mission Indradhanush",
        "category": "immunisation",
        "target": "Children under 2, pregnant women",
        "benefit": "Free vaccination: BCG, DPT, OPV, Hepatitis B, Hib, PCV, Rotavirus, MR, JE (state-wise), IPV",
        "eligibility": "All children and pregnant women; focus on unvaccinated/partially vaccinated",
        "website": "https://nhm.gov.in/index1.php?lang=1&level=2&sublinkid=1021&lid=592",
    },
    {
        "id": "ayushman_arogya_mandir",
        "name": "Ayushman Arogya Mandir (AB-HWC)",
        "category": "primary_care",
        "target": "All citizens",
        "benefit": "12 service packages at Sub-Health Centres/PHCs including NCD screening, maternal care, ICTC, palliative care",
        "eligibility": "All citizens; no registration required for walk-in services",
        "website": "https://ab-hwc.nhp.gov.in",
    },
    {
        "id": "pm_national_dialysis",
        "name": "National Dialysis Programme",
        "category": "chronic_disease",
        "target": "Patients with chronic kidney disease / end-stage renal disease",
        "benefit": "Free haemodialysis at district hospitals",
        "eligibility": "BPL patients; available at empanelled district hospital dialysis units",
        "website": "https://nhm.gov.in",
    },
]

# ── Simple in-memory cache for SERPER search results ─────────────────────────
_search_cache: dict[str, tuple[float, str]] = {}
_CACHE_TTL = 3600  # 1 hour


def _serper_search(query: str) -> str:
    """Call Google SERPER API for live web search results, with TTL cache."""
    api_key = os.getenv("SERPER_API_KEY")
    if not api_key:
        return ""

    cache_key = query.lower().strip()
    now = time.time()
    if cache_key in _search_cache:
        ts, cached = _search_cache[cache_key]
        if now - ts < _CACHE_TTL:
            return cached

    try:
        resp = httpx.post(
            "https://google.serper.dev/search",
            json={"q": query + " India government scheme", "num": 5},
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            timeout=8,
        )
        if resp.status_code == 200:
            data = resp.json()
            snippets = []
            for item in data.get("organic", [])[:5]:
                snippets.append(f"{item.get('title','')} — {item.get('snippet','')}")
            result = "\n".join(snippets)
            _search_cache[cache_key] = (now, result)
            return result
    except Exception:
        pass
    return ""


# ── Routes ───────────────────────────────────────────────────────────────────

@router.get("/list")
def list_schemes():
    """Return all tracked government schemes."""
    return {"schemes": _SCHEMES, "total": len(_SCHEMES)}


class SchemeQuery(BaseModel):
    query: str
    language: str = "en"
    scheme_id: str | None = None


@router.post("/info")
def scheme_info(body: SchemeQuery):
    """AI-powered answer to a government scheme query."""
    safe_query = _sanitize_external(body.query, max_chars=500)
    if not safe_query:
        raise HTTPException(status_code=400, detail="Query must not be empty")

    # Find relevant schemes
    q_lower = safe_query.lower()
    relevant = [
        s for s in _SCHEMES
        if any(kw in q_lower for kw in [s["id"], s["name"].lower()[:12], s["category"].replace("_", " ")])
    ]
    if not relevant:
        relevant = _SCHEMES  # fall back to all

    scheme_context = "\n\n".join(
        f"**{s['name']}** (ID: {s['id']})\n"
        f"Target: {s['target']}\nBenefit: {s['benefit']}\nEligibility: {s['eligibility']}"
        for s in relevant[:5]
    )

    web_context = _serper_search(safe_query)

    lang_map = {"hi": "Hindi", "bn": "Bengali", "en": "English"}
    lang_name = lang_map.get((body.language or "en").lower(), "English")
    lang_instr = f" Respond in {lang_name}." if lang_name != "English" else ""

    prompt = (
        f"A Community Health Worker asks: {safe_query}\n\n"
        f"Available scheme data:\n{scheme_context}\n"
        + (f"\nAdditional web context:\n{web_context}\n" if web_context else "")
        + f"\nProvide a clear, practical answer covering eligibility, benefits, and how to apply.{lang_instr} "
        "Keep it under 300 words. Use plain text only, no markdown."
    )

    answer = ai_complete(
        prompt,
        system=(
            "You are a government scheme advisor for Community Health Workers in India. "
            "Explain schemes clearly in simple language. Always mention eligibility criteria. "
            "If unsure, direct the user to the official website or local ASHA/ANM."
        ),
        max_tokens=600,
        temperature=0.2,
    ) or _scheme_static_answer(safe_query, relevant)

    log_action("query_scheme", "scheme", details=safe_query[:100])
    return {
        "query": safe_query,
        "answer": answer,
        "relevant_schemes": [s["id"] for s in relevant[:3]],
        "language": body.language,
    }


def _scheme_static_answer(query: str, schemes: list) -> str:
    if not schemes:
        return "Please contact your local ANM or ASHA worker for scheme information."
    s = schemes[0]
    return (
        f"{s['name']}: {s['benefit']}. "
        f"Eligible for: {s['eligibility']}. "
        f"For more details, visit {s.get('website', 'your nearest health centre')}."
    )


@router.get("/info/{scheme_id}")
def get_scheme(scheme_id: str):
    """Get details of a specific scheme by ID."""
    scheme = next((s for s in _SCHEMES if s["id"] == scheme_id), None)
    if not scheme:
        raise HTTPException(status_code=404, detail=f"Scheme '{scheme_id}' not found")
    return scheme
