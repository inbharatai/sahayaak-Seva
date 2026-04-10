import logging
from database import get_db

logger = logging.getLogger("sahaayak.audit")

# Maximum length for freeform detail strings to guard against log injection / oversized writes
_MAX_DETAIL_LENGTH = 500
_MAX_ACTION_LENGTH = 100
_MAX_ENTITY_TYPE_LENGTH = 100


def _sanitize(text: str | None, max_length: int = _MAX_DETAIL_LENGTH) -> str | None:
    if text is None:
        return None
    # Strip control characters and truncate
    sanitized = text.replace("\n", " ").replace("\r", " ").replace("\x00", "")
    return sanitized[:max_length]


def log_action(action: str, entity_type: str | None = None, entity_id: int | None = None, details: str | None = None):
    safe_action = _sanitize(action, _MAX_ACTION_LENGTH) or "unknown"
    safe_entity_type = _sanitize(entity_type, _MAX_ENTITY_TYPE_LENGTH)
    safe_details = _sanitize(details)
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO audit_logs (action, entity_type, entity_id, details) VALUES (?, ?, ?, ?)",
                (safe_action, safe_entity_type, entity_id, safe_details)
            )
    except Exception:
        logger.exception("Failed to write audit log: action=%s", action)


def get_audit_logs(limit: int = 100, entity_type: str | None = None, offset: int = 0) -> tuple[list[dict], int]:
    """Return (logs, total_count) in a single DB connection to avoid double round-trip."""
    with get_db() as conn:
        if entity_type:
            rows = conn.execute(
                "SELECT * FROM audit_logs WHERE entity_type = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (entity_type, limit, offset)
            ).fetchall()
            total = conn.execute(
                "SELECT COUNT(*) as cnt FROM audit_logs WHERE entity_type = ?",
                (entity_type,)
            ).fetchone()["cnt"]
        else:
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset)
            ).fetchall()
            total = conn.execute("SELECT COUNT(*) as cnt FROM audit_logs").fetchone()["cnt"]
        return [dict(r) for r in rows], total


def get_audit_entity_types() -> list[str]:
    """Return distinct entity_type values that actually exist in the audit log."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT DISTINCT entity_type FROM audit_logs WHERE entity_type IS NOT NULL ORDER BY entity_type"
        ).fetchall()
        return [r["entity_type"] for r in rows]


def get_audit_log_count(entity_type: str | None = None) -> int:
    """Return total count of audit logs, optionally filtered by entity_type."""
    with get_db() as conn:
        if entity_type:
            row = conn.execute(
                "SELECT COUNT(*) as cnt FROM audit_logs WHERE entity_type = ?",
                (entity_type,)
            ).fetchone()
        else:
            row = conn.execute("SELECT COUNT(*) as cnt FROM audit_logs").fetchone()
        return row["cnt"]
