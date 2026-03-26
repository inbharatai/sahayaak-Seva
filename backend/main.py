import sys
import os
import hmac
import time
import logging
from collections import defaultdict, deque
from typing import Deque

sys.path.insert(0, os.path.dirname(__file__))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from database import init_db
from routers import chat, voice, ocr, translation, children, mothers, nutrition, schemes, reports, notes, news, tasks, email, push, alerts
from utils.audit import get_audit_logs
from utils.growth import classify_growth

logger = logging.getLogger("sahaayak")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

API_KEY = os.getenv("SAHAAYAK_API_KEY", "")
REQUIRE_API_KEY = os.getenv("SAHAAYAK_REQUIRE_API_KEY", "true").strip().lower() == "true"
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("SAHAAYAK_RATE_LIMIT_WINDOW_SECONDS", "60"))
RATE_LIMIT_MAX_REQUESTS = int(os.getenv("SAHAAYAK_RATE_LIMIT_MAX_REQUESTS", "180"))
MAX_BUCKET_IPS = int(os.getenv("SAHAAYAK_MAX_BUCKET_IPS", "10000"))
MAX_REQUEST_BODY_BYTES = int(os.getenv("SAHAAYAK_MAX_REQUEST_BODY_BYTES", str(10 * 1024 * 1024)))

_request_buckets: dict[str, Deque[float]] = defaultdict(deque)

_default_origins = [
    "http://localhost:3000",
    "http://localhost:3001",
    "http://localhost:3006",
    "http://localhost:3009",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:3001",
    "http://127.0.0.1:3006",
    "http://127.0.0.1:3009",
]
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("SAHAAYAK_CORS_ORIGINS", ",".join(_default_origins)).split(",")
    if origin.strip()
]

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'",
}


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _is_public_route(path: str) -> bool:
    return (
        path == "/"
        or path == "/api/health"
        or path.startswith("/docs")
        or path.startswith("/openapi")
        or path.startswith("/redoc")
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if REQUIRE_API_KEY and not API_KEY:
        raise RuntimeError("SAHAAYAK_API_KEY is required when SAHAAYAK_REQUIRE_API_KEY=true")
    yield


app = FastAPI(
    title="Sahaayak Seva API",
    description="AI-powered platform for Anganwadi workers and government service delivery",
    version="1.0.0",
    lifespan=lifespan
)

# CORS for Next.js frontend (allow both 3000 and 3001 for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "x-api-key"],
)


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    path = request.url.path

    if request.method == "OPTIONS":
        return await call_next(request)

    # Enforce request body size limit
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_REQUEST_BODY_BYTES:
        return JSONResponse(status_code=413, content={"detail": "Request body too large"})

    # Enforce API key for non-public routes.
    if REQUIRE_API_KEY and not _is_public_route(path):
        provided = request.headers.get("x-api-key", "")
        if not provided or not hmac.compare_digest(provided, API_KEY):
            logger.warning("Unauthorized request to %s from %s", path, _get_client_ip(request))
            return JSONResponse(status_code=401, content={"detail": "Unauthorized"})

    # Basic per-IP rate limiter with bucket eviction.
    client_ip = _get_client_ip(request)
    now = time.time()
    bucket = _request_buckets[client_ip]
    while bucket and now - bucket[0] > RATE_LIMIT_WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX_REQUESTS:
        logger.warning("Rate limited: %s", client_ip)
        return JSONResponse(status_code=429, content={"detail": "Too many requests"})
    bucket.append(now)

    # Evict stale IPs to prevent unbounded memory growth
    if len(_request_buckets) > MAX_BUCKET_IPS:
        stale = [ip for ip, b in _request_buckets.items() if not b or now - b[-1] > RATE_LIMIT_WINDOW_SECONDS * 2]
        for ip in stale:
            del _request_buckets[ip]

    response = await call_next(request)

    # Attach security headers to every response
    for header, value in SECURITY_HEADERS.items():
        response.headers[header] = value

    return response

# Register routers
app.include_router(chat.router)
app.include_router(voice.router)
app.include_router(ocr.router)
app.include_router(translation.router)
app.include_router(children.router)
app.include_router(mothers.router)
app.include_router(nutrition.router)
app.include_router(schemes.router)
app.include_router(reports.router)
app.include_router(notes.router)
app.include_router(news.router)
app.include_router(tasks.router)
app.include_router(email.router)
app.include_router(push.router)
app.include_router(alerts.router)


@app.get("/")
def root():
    return {
        "name": "Sahaayak Seva",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "docs": "/docs",
            "chat": "/api/chat",
            "voice": "/api/voice",
            "ocr": "/api/ocr",
            "translation": "/api/translation",
            "children": "/api/children",
            "mothers": "/api/mothers",
            "nutrition": "/api/nutrition",
            "schemes": "/api/schemes",
            "reports": "/api/reports",
            "notes": "/api/notes",
            "tasks": "/api/tasks",
            "email": "/api/email",
            "push": "/api/push",
            "alerts": "/api/alerts"
        }
    }


@app.get("/api/health")
def health_check():
    return {"status": "healthy"}


@app.get("/api/audit-logs")
def audit_logs(limit: int = 50, entity_type: str = None):
    if limit < 1 or limit > 500:
        limit = 50
    return {"logs": get_audit_logs(limit, entity_type)}


# Offline sync endpoint
@app.post("/api/sync")
def sync_offline_data(data: dict):
    """Receive queued offline data and process it."""
    from database import get_db
    results = []

    items = data.get("items", [])
    if not isinstance(items, list):
        return JSONResponse(status_code=400, content={"detail": "items must be a list"})
    # Limit batch size
    items = items[:100]
    for item in items:
        try:
            endpoint = item.get("endpoint", "")
            payload = item.get("payload", {})

            with get_db() as conn:
                if endpoint == "/api/children/":
                    try:
                        age_months = int(payload.get("age_months", 0))
                        weight = float(payload.get("weight", 0))
                        height = float(payload.get("height", 0))
                    except (ValueError, TypeError):
                        raise ValueError("Invalid numeric fields in children payload")
                    growth = classify_growth(age_months, weight, height)
                    conn.execute(
                        """INSERT INTO children (name, age_months, weight, height, gender, guardian_name, guardian_phone, classification, notes)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            payload.get("name"),
                            payload.get("age_months"),
                            payload.get("weight"),
                            payload.get("height"),
                            payload.get("gender", "unknown"),
                            payload.get("guardian_name"),
                            payload.get("guardian_phone"),
                            growth["classification"],
                            payload.get("notes"),
                        ),
                    )
                elif endpoint == "/api/mothers/":
                    conn.execute(
                        """INSERT INTO mothers (name, age, phone, address, due_date, last_visit, health_notes, risk_level, num_children)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            payload.get("name"),
                            payload.get("age"),
                            payload.get("phone"),
                            payload.get("address"),
                            payload.get("due_date"),
                            payload.get("last_visit"),
                            payload.get("health_notes"),
                            payload.get("risk_level", "normal"),
                            payload.get("num_children", 0),
                        ),
                    )
                else:
                    raise ValueError(f"Unsupported sync endpoint: {endpoint}")

            results.append({"endpoint": endpoint, "status": "synced"})
        except Exception as e:
            results.append({"endpoint": item.get("endpoint", ""), "status": "error", "error": str(e)})

    return {"synced": len([r for r in results if r["status"] == "synced"]), "results": results}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8001))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)

