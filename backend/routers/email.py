from fastapi import APIRouter, HTTPException, Query
from database import get_db
from models import EmailCredentials, EmailSend, EmailCompose
from utils.api_response import paginated
from utils.audit import log_action
from utils.email_reader import (
    test_imap_connection, fetch_inbox, summarize_inbox,
    fetch_email_body, send_email, ai_compose_email,
)

router = APIRouter(prefix="/api/email", tags=["email"])


def _get_credentials():
    with get_db() as conn:
        row = conn.execute("SELECT value FROM app_config WHERE key = 'email_credentials'").fetchone()
    if not row:
        return None
    import json
    return json.loads(row["value"])


@router.get("/status")
def email_status():
    """Health-check: report whether email credentials are configured."""
    creds = _get_credentials()
    return {"configured": creds is not None, "email": creds.get("email") if creds else None}


@router.get("/credentials")
def check_credentials():
    creds = _get_credentials()
    return {"configured": creds is not None}


@router.post("/credentials")
def save_credentials(req: EmailCredentials):
    host = req.imap_host or "imap.gmail.com"
    if not test_imap_connection(req.email, req.app_password, host):
        raise HTTPException(400, "IMAP connection failed. Check credentials.")

    import json
    creds = json.dumps({"email": req.email, "app_password": req.app_password, "imap_host": host})
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO app_config (key, value) VALUES ('email_credentials', ?)",
            (creds,),
        )
    log_action("create", "email_config", details=f"email={req.email}")
    return {"status": "connected"}


@router.delete("/credentials")
def remove_credentials():
    with get_db() as conn:
        conn.execute("DELETE FROM app_config WHERE key = 'email_credentials'")
    log_action("delete", "email_config")
    return {"status": "removed"}


@router.get("/inbox")
def get_inbox(
    days: int = 7,
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    response_format: str = Query(
        default="list",
        pattern="^(list|page)$",
        alias="format",
        description="Response format: list (default wrapper) or page",
    ),
):
    creds = _get_credentials()
    if not creds:
        raise HTTPException(400, "Email not configured")
    days = min(max(days, 1), 90)

    if response_format == "page":
        fetch_limit = min(max(offset + limit, 1), 50)
        emails = fetch_inbox(
            creds["email"],
            creds["app_password"],
            creds.get("imap_host", "imap.gmail.com"),
            days,
            fetch_limit,
        )
        items = emails[offset: offset + limit]
        return paginated(items, len(emails), limit, offset)

    emails = fetch_inbox(creds["email"], creds["app_password"], creds.get("imap_host", "imap.gmail.com"), days, limit)
    return {"emails": emails}


@router.get("/summarize")
def get_summary(days: int = 3, target_language: str = "en"):
    creds = _get_credentials()
    if not creds:
        raise HTTPException(400, "Email not configured")
    days = min(max(days, 1), 30)
    emails = fetch_inbox(creds["email"], creds["app_password"], creds.get("imap_host", "imap.gmail.com"), days, 20)
    result = summarize_inbox(emails, target_language)
    return result


@router.get("/message/{uid}")
def get_message(uid: str):
    """Fetch full email body by UID."""
    creds = _get_credentials()
    if not creds:
        raise HTTPException(400, "Email not configured")
    result = fetch_email_body(
        creds["email"], creds["app_password"], uid,
        creds.get("imap_host", "imap.gmail.com"),
    )
    if not result:
        raise HTTPException(404, "Email not found")
    return result


@router.post("/send")
def send_message(req: EmailSend):
    """Send an email via Gmail SMTP (uses same app password)."""
    creds = _get_credentials()
    if not creds:
        raise HTTPException(400, "Email not configured")
    success = send_email(
        creds["email"], creds["app_password"],
        req.to, req.subject, req.body,
        reply_to_message_id=req.reply_to_message_id,
    )
    if not success:
        raise HTTPException(500, "Failed to send email. Check credentials and recipient.")
    log_action("create", "email_sent", details=f"to={req.to}, subject={req.subject[:50]}")
    return {"status": "sent", "to": req.to}


@router.post("/compose")
def compose_message(req: EmailCompose):
    """AI-powered email composition, reply drafting, or editing."""
    action = req.action if req.action in ("compose", "reply", "edit") else "compose"
    result = ai_compose_email(
        req.instruction, req.target_language,
        context=req.context or "", action=action,
    )
    if result.get("error"):
        raise HTTPException(503, result["error"])
    return result
