from fastapi import APIRouter
from models import SchemeQuery
from utils.ai import scheme_info
from utils.audit import log_action

router = APIRouter(prefix="/api/schemes", tags=["Government Schemes"])

SCHEME_LIST = [
    {
        "id": "poshan",
        "name": "POSHAN Abhiyaan",
        "full_name": "PM's Overarching Scheme for Holistic Nourishment",
        "category": "Nutrition"
    },
    {
        "id": "pmmvy",
        "name": "PM Matru Vandana Yojana",
        "full_name": "Pradhan Mantri Matru Vandana Yojana",
        "category": "Maternity Benefit"
    },
    {
        "id": "jsy",
        "name": "Janani Suraksha Yojana",
        "full_name": "Janani Suraksha Yojana",
        "category": "Safe Motherhood"
    },
    {
        "id": "pmay",
        "name": "PMAY",
        "full_name": "Pradhan Mantri Awas Yojana",
        "category": "Housing"
    },
    {
        "id": "icds",
        "name": "ICDS",
        "full_name": "Integrated Child Development Services",
        "category": "Child Development"
    },
    {
        "id": "jssk",
        "name": "JSSK",
        "full_name": "Janani Shishu Suraksha Karyakram",
        "category": "Free Healthcare"
    }
]


@router.get("/list")
def list_schemes():
    return {"schemes": SCHEME_LIST}


@router.post("/info")
def get_scheme_info(query: SchemeQuery):
    result = scheme_info(query.scheme_name, query.query, query.state)
    details = query.scheme_name or query.query or "general"
    if query.state:
        details = f"{details} | state={query.state}"
    try:
        log_action("scheme_query", "scheme", details=details)
    except Exception:
        pass
    return {"scheme": query.scheme_name, "information": result}


@router.get("/info/{scheme_id}")
def get_scheme_by_id(scheme_id: str):
    scheme_map = {
        "poshan": "POSHAN Abhiyaan",
        "pmmvy": "PM Matru Vandana Yojana",
        "jsy": "Janani Suraksha Yojana",
        "pmay": "PMAY",
        "icds": "ICDS",
        "jssk": "JSSK"
    }
    name = scheme_map.get(scheme_id)
    if not name:
        return {"error": "Scheme not found"}

    result = scheme_info(name)
    try:
        log_action("scheme_query", "scheme", details=name)
    except Exception:
        pass
    return {"scheme": name, "information": result}
