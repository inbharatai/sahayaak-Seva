from fastapi import APIRouter, Query
from database import get_db
from utils.api_response import paginated
from utils.audit import log_action

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/pending")
def get_pending_alerts(
    response_format: str = Query(
        default="list",
        pattern="^(list|page)$",
        alias="format",
        description="Response format: list (default wrapper) or page",
    ),
):
    alerts = []
    audit_entries = []
    with get_db() as conn:
        # Pending reminders due within 15 minutes
        reminders = conn.execute(
            """SELECT id, title, description, due_date, category
               FROM reminders
               WHERE is_completed = 0 AND notified = 0
               AND due_date <= datetime('now', '+15 minutes')
               ORDER BY due_date ASC LIMIT 20"""
        ).fetchall()
        for r in reminders:
            alerts.append({
                "id": r["id"],
                "type": "reminder",
                "title": r["title"],
                "description": r["description"],
                "due": r["due_date"],
                "priority": "medium",
            })
            conn.execute("UPDATE reminders SET notified = 1 WHERE id = ?", (r["id"],))
            audit_entries.append(("notify_reminder", "reminder", r["id"], f"due={r['due_date']}"))

        # Active tasks due within 15 minutes
        tasks = conn.execute(
            """SELECT id, title, description, due_at, priority
               FROM tasks
               WHERE status = 'active' AND notified = 0
               AND due_at <= datetime('now', '+15 minutes')
               ORDER BY due_at ASC LIMIT 20"""
        ).fetchall()
        for t in tasks:
            alerts.append({
                "id": t["id"],
                "type": "task",
                "title": t["title"],
                "description": t["description"],
                "due": t["due_at"],
                "priority": t["priority"],
            })
            conn.execute("UPDATE tasks SET notified = 1 WHERE id = ?", (t["id"],))
            audit_entries.append(("notify_task", "task", t["id"], f"due={t['due_at']}"))

    for action, entity_type, entity_id, details in audit_entries:
        log_action(action, entity_type, entity_id=entity_id, details=details)

    if response_format == "page":
        return paginated(alerts, len(alerts), len(alerts), 0)

    return {"alerts": alerts}
