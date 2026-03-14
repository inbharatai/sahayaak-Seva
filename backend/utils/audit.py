import logging
from database import get_db

logger = logging.getLogger("sahaayak.audit")

# Maximum length for freeform detail strings to guard against log injection / oversized writes
_MAX_DETAIL_LENGTH = 500


def _sanitize(text: str | None) -> str | None:
    if text is None:
        return None
    # Strip control characters and truncate
    sanitized = text.replace("\n", " ").replace("\r", " ").replace("\x00", "")
    return sanitized[:_MAX_DETAIL_LENGTH]


def log_action(action: str, entity_type: str = None, entity_id: int = None, details: str = None):
    safe_details = _sanitize(details)
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO audit_logs (action, entity_type, entity_id, details) VALUES (?, ?, ?, ?)",
                (action, entity_type, entity_id, safe_details)
            )
    except Exception:
        logger.exception("Failed to write audit log: action=%s", action)


def get_audit_logs(limit: int = 100, entity_type: str = None):
    with get_db() as conn:
        if entity_type:
            rows = conn.execute(
                "SELECT * FROM audit_logs WHERE entity_type = ? ORDER BY created_at DESC LIMIT ?",
                (entity_type, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
