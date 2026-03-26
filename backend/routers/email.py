from fastapi import APIRouter, HTTPException
from database import get_db
from models import EmailCredentials
from utils.audit import log_action
from utils.email_reader import test_imap_connection, fetch_inbox, summarize_inbox

router = APIRouter(prefix="/api/email", tags=["email"])


def _get_credentials():
    with get_db() as conn:
        row = conn.execute("SELECT value FROM app_config WHERE key = 'email_credentials'").fetchone()
    if not row:
        return None
    import json
    return json.loads(row["value"])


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
def get_inbox(days: int = 7, limit: int = 20):
    creds = _get_credentials()
    if not creds:
        raise HTTPException(400, "Email not configured")
    days = min(max(days, 1), 90)
    limit = min(max(limit, 1), 50)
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
