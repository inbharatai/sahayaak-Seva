import sys
import os
import hmac
import time
import logging
from uuid import uuid4
from datetime import datetime, timezone
from collections import defaultdict, deque
from typing import Deque

sys.path.insert(0, os.path.dirname(__file__))

from contextlib import asynccontextmanager
from fastapi import FastAPI, Query
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from database import init_db, get_db
from routers import chat, voice, ocr, translation, nutrition, reports, notes, tasks, email, push, alerts, calendar, field_survey, patients, children, mothers, schemes, news, fhir, encounters, analytics
from utils.audit import get_audit_logs, log_action, get_audit_entity_types
from utils.api_response import legacy_or_strict_error, strict_error_payload, wants_strict_errors
from utils.growth import classify_growth

logger = logging.getLogger("sahaayak")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

API_KEY = os.getenv("SAHAAYAK_API_KEY", "")
# Auto-disable API key requirement when no key is configured
_require_env = os.getenv("SAHAAYAK_REQUIRE_API_KEY", "").strip().lower()
REQUIRE_API_KEY = _require_env == "true" and bool(API_KEY)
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
    "https://rhcf-seva-web.onrender.com",
    # Railway production frontend
    "https://rhcf-seva-web-production.up.railway.app",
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

APP_VERSION = "1.0.0"
API_ENDPOINTS = {
    "chat": "/api/chat",
    "voice": "/api/voice",
    "ocr": "/api/ocr",
    "translation": "/api/translation",
    "nutrition": "/api/nutrition",
    "reports": "/api/reports",
    "notes": "/api/notes",
    "tasks": "/api/tasks",
    "email": "/api/email",
    "push": "/api/push",
    "alerts": "/api/alerts",
    "calendar": "/api/calendar",
    "field_survey": "/api/field-survey",
    "patients": "/api/patients",
    "children": "/api/children",
    "mothers": "/api/mothers",
    "schemes": "/api/schemes",
    "news": "/api/news",
    "fhir": "/api/fhir",
    "audit_logs": "/api/audit-logs",
    "sync": "/api/sync",
}


def _load_app_config(key: str) -> dict | None:
    """Load a JSON value from the app_config table."""
    import json as _json
    try:
        with get_db() as conn:
            row = conn.execute("SELECT value FROM app_config WHERE key = ?", (key,)).fetchone()
        if row:
            return _json.loads(row["value"])
    except Exception:
        pass
    return None


def _fire_due_reminders():
    """Poll for due reminders and send email + push notifications."""
    try:
        with get_db() as conn:
            rows = conn.execute(
                "SELECT * FROM reminders WHERE is_completed = 0 AND notified = 0 "
                "AND due_date <= datetime('now')"
            ).fetchall()

        if not rows:
            return

        for row in rows:
            reminder = dict(row)
            title = reminder["title"]
            desc = reminder.get("description") or ""

            # Email notification
            try:
                email_creds = _load_app_config("email_credentials")
                if email_creds:
                    from utils.email_reader import send_email
                    send_email(
                        email_creds["email"],
                        email_creds["app_password"],
                        email_creds["email"],
                        f"⏰ Reminder Due: {title}",
                        f"Your reminder is now due.\n\nTitle: {title}\nDetails: {desc}\nDue: {reminder['due_date']}\n\n— Sahaayak Seva",
                    )
            except Exception as e:
                logger.warning("Reminder email failed for id=%s: %s", reminder["id"], e)

            # Web push notification
            try:
                from utils.push import broadcast_push
                broadcast_push(
                    title=f"⏰ {title}",
                    body=desc[:200] if desc else "Reminder is now due",
                    url="/reports",
                )
            except Exception as e:
                logger.warning("Reminder push failed for id=%s: %s", reminder["id"], e)

            # Mark notified
            try:
                with get_db() as conn:
                    conn.execute("UPDATE reminders SET notified = 1 WHERE id = ?", (reminder["id"],))
                log_action("notify_reminder", "reminder", entity_id=reminder["id"])
            except Exception as e:
                logger.warning("Failed to mark reminder %s notified: %s", reminder["id"], e)

    except Exception as e:
        logger.warning("_fire_due_reminders error: %s", e)


# Per-entity cooldown for critical health alerts: { date_str -> set of (category, entity_id) }
# Resets daily; prevents the same entity from re-alerting every 30-min tick.
_health_alert_notified: dict[str, set] = {}


def _fire_critical_health_alerts():
    """Poll for high-risk mothers, near-delivery cases, and severely underweight children; send push alerts.

    Each entity is notified at most once per calendar day — subsequent 30-min ticks are
    skipped for already-notified entries.  The daily set is cleared automatically at midnight.
    """
    from datetime import date as _date_cls
    try:
        from utils.push import broadcast_push

        today = _date_cls.today().isoformat()
        # Reset cooldown set when the calendar day rolls over
        if today not in _health_alert_notified:
            _health_alert_notified.clear()
            _health_alert_notified[today] = set()
        already_notified = _health_alert_notified[today]

        with get_db() as conn:
            # High-risk mothers not visited in the last 7 days
            high_risk = conn.execute(
                "SELECT name, id FROM patients WHERE type = 'mother' AND risk_level = 'high' "
                "AND (last_visit IS NULL OR last_visit < date('now', '-7 days'))"
            ).fetchall()

            # Mothers with delivery in the next 7 days
            near_delivery = conn.execute(
                "SELECT name, id, due_date FROM patients "
                "WHERE type = 'mother' AND due_date IS NOT NULL AND due_date BETWEEN date('now') AND date('now', '+7 days')"
            ).fetchall()

            # Severely underweight children
            severe_children = conn.execute(
                "SELECT name, id FROM patients WHERE type = 'child' AND classification = 'severe_underweight'"
            ).fetchall()

        # Only alert for entities not already notified today
        new_high_risk = [r for r in high_risk if ("hr", r["id"]) not in already_notified]
        new_near_delivery = [r for r in near_delivery if ("nd", r["id"]) not in already_notified]
        new_severe = [r for r in severe_children if ("sc", r["id"]) not in already_notified]

        if new_high_risk:
            names = ", ".join(r["name"] for r in new_high_risk[:5])
            extra = f" (+{len(new_high_risk) - 5} more)" if len(new_high_risk) > 5 else ""
            broadcast_push(
                title="🔴 High-Risk Mothers Need Attention",
                body=f"{names}{extra} — unvisited for 7+ days",
                url="/patients",
            )
            for r in new_high_risk:
                already_notified.add(("hr", r["id"]))
            logger.info("Critical health push: %d high-risk mothers", len(new_high_risk))

        if new_near_delivery:
            names = ", ".join(r["name"] for r in new_near_delivery[:5])
            extra = f" (+{len(new_near_delivery) - 5} more)" if len(new_near_delivery) > 5 else ""
            broadcast_push(
                title="🟡 Deliveries Due This Week",
                body=f"{names}{extra} — delivery within 7 days",
                url="/patients",
            )
            for r in new_near_delivery:
                already_notified.add(("nd", r["id"]))
            logger.info("Critical health push: %d near-delivery mothers", len(new_near_delivery))

        if new_severe:
            names = ", ".join(r["name"] for r in new_severe[:5])
            extra = f" (+{len(new_severe) - 5} more)" if len(new_severe) > 5 else ""
            broadcast_push(
                title="🚨 Severely Underweight Children",
                body=f"{names}{extra} — immediate attention needed",
                url="/patients",
            )
            for r in new_severe:
                already_notified.add(("sc", r["id"]))
            logger.info("Critical health push: %d severely underweight children", len(new_severe))

    except Exception as e:
        logger.warning("_fire_critical_health_alerts error: %s", e)


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _is_public_route(path: str) -> bool:
    return (
        path == "/"
        or path == "/api"
        or path == "/api/health"
        or path.startswith("/docs")
        or path.startswith("/openapi")
        or path.startswith("/redoc")
    )


def _status_to_error_code(status_code: int) -> str:
    mapping = {
        400: "bad_request",
        401: "unauthorized",
        403: "forbidden",
        404: "not_found",
        409: "conflict",
        413: "payload_too_large",
        422: "validation_error",
        429: "rate_limited",
        500: "internal_server_error",
        503: "service_unavailable",
    }
    return mapping.get(status_code, "request_error")


def _error_response(
    request: Request,
    *,
    status_code: int,
    detail: object,
    code: str | None = None,
    details: dict | list | None = None,
) -> JSONResponse:
    payload = legacy_or_strict_error(
        request,
        status_code=status_code,
        detail=detail,
        code=code or _status_to_error_code(status_code),
        details=details,
    )
    request_id = getattr(getattr(request, "state", object()), "request_id", "")
    headers = {"x-request-id": request_id} if request_id else None
    return JSONResponse(status_code=status_code, content=payload, headers=headers)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()

    # Start background scheduler for due-date notifications
    scheduler = None
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        scheduler = BackgroundScheduler()
        scheduler.add_job(_fire_due_reminders, "interval", minutes=1, id="reminder_notifier")
        scheduler.add_job(_fire_critical_health_alerts, "interval", minutes=30, id="health_alert_notifier")
        scheduler.start()
        logger.info("APScheduler started — reminder notifications active")
    except ImportError:
        logger.warning("apscheduler not installed — due-date notifications disabled")
    except Exception as e:
        logger.warning("Failed to start scheduler: %s", e)

    yield

    if scheduler:
        scheduler.shutdown(wait=False)


app = FastAPI(
    title="Sahaayak Seva API",
    description="AI-powered platform for Community Health Workers and government service delivery",
    version=APP_VERSION,
    lifespan=lifespan
)

# CORS for Next.js frontend (allow both 3000 and 3001 for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "x-user-ref",
        "x-api-key",
        "x-request-id",
        "x-error-format",
        "x-sahaayak-error-format",
    ],
)


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    path = request.url.path
    request_id = request.headers.get("x-request-id", "").strip() or str(uuid4())
    request.state.request_id = request_id

    if request.method == "OPTIONS":
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        return response

    # Enforce request body size limit
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_REQUEST_BODY_BYTES:
        return _error_response(request, status_code=413, detail="Request body too large")

    # Optional API key enforcement (only active when both env vars are set).
    # When no SAHAAYAK_API_KEY is configured, all routes are open — rate limiting
    # and CORS still protect against abuse.
    if API_KEY and REQUIRE_API_KEY and not _is_public_route(path):
        provided = request.headers.get("x-api-key", "")
        if not provided or not hmac.compare_digest(provided, API_KEY):
            logger.warning("Unauthorized request to %s from %s", path, _get_client_ip(request))
            return _error_response(request, status_code=401, detail="Unauthorized")

    # Basic per-IP rate limiter with bucket eviction.
    client_ip = _get_client_ip(request)
    now = time.time()
    bucket = _request_buckets[client_ip]
    while bucket and now - bucket[0] > RATE_LIMIT_WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX_REQUESTS:
        logger.warning("Rate limited: %s", client_ip)
        return _error_response(request, status_code=429, detail="Too many requests")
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
    response.headers["x-request-id"] = request_id

    return response


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return _error_response(
        request,
        status_code=exc.status_code,
        detail=exc.detail,
        code=_status_to_error_code(exc.status_code),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    if not wants_strict_errors(request):
        request_id = getattr(getattr(request, "state", object()), "request_id", "")
        headers = {"x-request-id": request_id} if request_id else None
        return JSONResponse(status_code=422, content={"detail": exc.errors()}, headers=headers)

    request_id = getattr(getattr(request, "state", object()), "request_id", None)
    payload = strict_error_payload(
        status_code=422,
        code="validation_error",
        message="Validation failed",
        request_id=request_id,
        details={"errors": exc.errors()},
    )
    headers = {"x-request-id": request_id} if request_id else None
    return JSONResponse(status_code=422, content=payload, headers=headers)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server error: %s", exc)
    # Include exception info in response for debugging (safe for internal API)
    detail = f"Internal server error: {type(exc).__name__}: {exc}"
    return _error_response(
        request,
        status_code=500,
        detail=detail,
        code="internal_server_error",
    )

# Register routers
app.include_router(chat.router)
app.include_router(voice.router)
app.include_router(ocr.router)
app.include_router(translation.router)
app.include_router(nutrition.router)
app.include_router(reports.router)
app.include_router(notes.router)
app.include_router(tasks.router)
app.include_router(email.router)
app.include_router(push.router)
app.include_router(alerts.router)
app.include_router(calendar.router)
app.include_router(field_survey.router)
app.include_router(patients.router)
app.include_router(encounters.router)
app.include_router(analytics.router)
app.include_router(children.router)
app.include_router(mothers.router)
app.include_router(schemes.router)
app.include_router(news.router)
app.include_router(fhir.router)


@app.get("/")
def root():
    return {
        "name": "Sahaayak Seva",
        "version": APP_VERSION,
        "status": "running",
        "endpoints": {
            "api_index": "/api",
            "docs": "/docs",
            **API_ENDPOINTS,
        }
    }


@app.get("/api")
def api_index():
    return {
        "name": "Sahaayak Seva API",
        "version": APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "health": "/api/health",
        "response_conventions": {
            "default_list_behavior": "List endpoints return arrays by default for backward compatibility",
            "paginated_behavior": "Use ?format=page on supported list endpoints to get {items, pagination}",
            "strict_error_behavior": "Default errors stay legacy; use ?error_format=strict or header x-error-format: strict for structured errors",
            "paginated_shape": {
                "items": [],
                "pagination": {
                    "total": 0,
                    "limit": 100,
                    "offset": 0,
                    "count": 0,
                    "has_more": False,
                },
            },
            "strict_error_shape": {
                "error": {
                    "code": "validation_error",
                    "message": "Validation failed",
                    "status": 422,
                    "request_id": "uuid",
                    "details": {"errors": []},
                },
                "meta": {"time_utc": "ISO-8601"},
            },
        },
        "endpoints": API_ENDPOINTS,
    }


@app.get("/api/health")
def health_check():
    from database import USE_POSTGRES
    return {
        "status": "healthy",
        "service": "sahaayak-seva-api",
        "version": APP_VERSION,
        "db_mode": "postgres" if USE_POSTGRES else "sqlite",
        "time_utc": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/health/db")
def health_check_db():
    """Diagnostic endpoint that tests database connectivity and returns details."""
    from database import get_db, USE_POSTGRES, DATABASE_URL
    # Mask the database URL password for security
    masked_url = DATABASE_URL
    if DATABASE_URL and "@" in DATABASE_URL:
        import re
        masked_url = re.sub(r'://([^:]+):([^@]+)@', r'://\1:***@', DATABASE_URL)

    result: dict = {
        "db_mode": "postgres" if USE_POSTGRES else "sqlite",
        "db_url_masked": masked_url if DATABASE_URL else "not configured",
    }
    try:
        with get_db() as conn:
            row = conn.execute(
                "SELECT COUNT(*) as cnt FROM patients"
            ).fetchone()
            result["patients_count"] = dict(row) if row else 0
            result["db_status"] = "connected"

            # Check if patient_encounters table exists
            if USE_POSTGRES:
                try:
                    enc_row = conn.execute(
                        "SELECT COUNT(*) as cnt FROM patient_encounters"
                    ).fetchone()
                    result["encounters_count"] = dict(enc_row) if enc_row else 0
                    result["encounters_table"] = "exists"
                except Exception as e:
                    result["encounters_table"] = f"missing: {e}"
                    result["encounters_error_type"] = type(e).__name__

            # List all tables
            if USE_POSTGRES:
                tables = [
                    dict(r) for r in conn.execute(
                        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
                    ).fetchall()
                ]
            else:
                tables = [
                    dict(r) for r in conn.execute(
                        "SELECT name as tablename FROM sqlite_master WHERE type='table' ORDER BY name"
                    ).fetchall()
                ]
            result["tables"] = tables

    except Exception as e:
        result["db_status"] = "error"
        result["error"] = str(e)
        result["error_type"] = type(e).__name__
    return result


@app.get("/api/audit-logs")
def audit_logs(
    limit: int = Query(50, ge=1, le=500, description="Rows per page"),
    entity_type: str | None = Query(None, max_length=100, description="Filter by entity type"),
    offset: int = Query(0, ge=0, description="Row offset for pagination"),
):
    logs, total = get_audit_logs(limit, entity_type, offset)
    return {"logs": logs, "total": total, "limit": limit, "offset": offset}


@app.get("/api/audit-logs/entity-types")
def audit_entity_types():
    """Return all distinct entity_type values that exist in audit logs."""
    return {"entity_types": get_audit_entity_types()}


# Offline sync endpoint
@app.post("/api/sync")
def sync_offline_data(data: dict):
    """Receive queued offline data and process it."""
    from database import get_db
    from utils.audit import log_action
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

            audit_entry = None
            with get_db() as conn:
                if endpoint == "/api/patients/":
                    patient_type = payload.get("type", "adult")
                    name = payload.get("name")
                    if not name:
                        raise ValueError("Patient name is required")

                    classification = None
                    risk_level = payload.get("risk_level", "normal")

                    if patient_type == "child":
                        try:
                            age_months = int(payload.get("age_months", 0))
                            weight = float(payload.get("weight", 0))
                            height = float(payload.get("height", 0))
                        except (ValueError, TypeError):
                            raise ValueError("Invalid numeric fields in child payload")
                        growth = classify_growth(age_months, weight, height)
                        classification = growth["classification"]

                    elif patient_type == "mother":
                        age = payload.get("age")
                        health_notes = payload.get("health_notes", "")
                        if age and int(age) < 18:
                            risk_level = "high"
                        elif age and int(age) > 35:
                            risk_level = "moderate"
                        if health_notes and any(w in health_notes.lower() for w in ["anemia", "diabetes", "hypertension"]):
                            risk_level = "high"

                    cur = conn.execute(
                        """INSERT INTO patients (type, name, age, age_months, gender, phone, address,
                           guardian_name, guardian_phone, weight, height, classification, due_date,
                           last_visit, risk_level, num_children, health_notes, notes)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            patient_type, name, payload.get("age"), payload.get("age_months"),
                            payload.get("gender", "unknown"), payload.get("phone"), payload.get("address"),
                            payload.get("guardian_name"), payload.get("guardian_phone"),
                            payload.get("weight"), payload.get("height"), classification,
                            payload.get("due_date"), payload.get("last_visit"),
                            risk_level, payload.get("num_children", 0),
                            payload.get("health_notes"), payload.get("notes"),
                        ),
                    )
                    patient_id = cur.lastrowid
                    audit_entry = (f"sync_create_{patient_type}", patient_type, patient_id,
                                   f"name={name}")

                elif endpoint == "/api/notes/":
                    title = payload.get("title", "").strip()
                    content = payload.get("content", "").strip()
                    if not title or not content:
                        raise ValueError("Note requires title and content")
                    cur = conn.execute(
                        "INSERT INTO notes (title, content, category, tags) VALUES (?, ?, ?, ?)",
                        (title[:300], content[:10000], payload.get("category", "general"), payload.get("tags")),
                    )
                    audit_entry = ("sync_create_note", "note", cur.lastrowid, f"title={title[:100]}")

                elif endpoint == "/api/notes/reminders":
                    title = payload.get("title", "").strip()
                    due_date = payload.get("due_date")
                    if not title or not due_date:
                        raise ValueError("Reminder requires title and due_date")
                    cur = conn.execute(
                        "INSERT INTO reminders (title, description, due_date, category) VALUES (?, ?, ?, ?)",
                        (title[:300], payload.get("description"), due_date, payload.get("category", "general")),
                    )
                    audit_entry = ("sync_create_reminder", "reminder", cur.lastrowid, f"title={title[:100]}")

                elif endpoint == "/api/reports/visits":
                    visit_type = payload.get("visit_type", "").strip()
                    visit_date = payload.get("visit_date")
                    if not visit_type or not visit_date:
                        raise ValueError("Visit requires visit_type and visit_date")
                    cur = conn.execute(
                        "INSERT INTO visits (visit_type, mother_id, child_id, visit_date, notes, worker_name, location) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (visit_type, payload.get("mother_id"), payload.get("child_id"), visit_date,
                         payload.get("notes"), payload.get("worker_name"), payload.get("location")),
                    )
                    audit_entry = ("sync_create_visit", "visit", cur.lastrowid, f"type={visit_type}")

                else:
                    raise ValueError(f"Unsupported sync endpoint: {endpoint}")

            if audit_entry:
                log_action(audit_entry[0], audit_entry[1], entity_id=audit_entry[2], details=audit_entry[3])
            results.append({"endpoint": endpoint, "status": "synced"})
        except Exception as e:
            results.append({"endpoint": item.get("endpoint", ""), "status": "error", "error": str(e)})

    return {"synced": len([r for r in results if r["status"] == "synced"]), "results": results}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8001))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)


