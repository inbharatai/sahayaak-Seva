from fastapi import APIRouter, HTTPException
from database import get_db
from models import TaskCreate, TaskUpdate
from utils.audit import log_action
from fastapi.responses import Response

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

# Explicit whitelist — only these Pydantic-mapped fields may appear in the dynamic UPDATE clause.
_ALLOWED_TASK_UPDATE_FIELDS = frozenset({"title", "description", "due_at", "priority", "status"})


def _ics_escape(s: str) -> str:
    return (s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


@router.get("/")
def list_tasks(status: str = None):
    with get_db() as conn:
        if status and status in ("active", "completed"):
            rows = conn.execute(
                "SELECT * FROM tasks WHERE status = ? ORDER BY due_at ASC", (status,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM tasks ORDER BY due_at ASC").fetchall()
    return [dict(r) for r in rows]


@router.post("/")
def create_task(req: TaskCreate):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (title, description, due_at, priority) VALUES (?, ?, ?, ?)",
            (req.title, req.description or "", req.due_at.isoformat(), req.priority),
        )
        task_id = cur.lastrowid
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    log_action("create", "task", task_id, f"title={req.title}")
    return dict(row)


@router.put("/{task_id}")
def update_task(task_id: int, req: TaskUpdate):
    fields = {
        k: v
        for k, v in req.model_dump(exclude_none=True).items()
        if k in _ALLOWED_TASK_UPDATE_FIELDS
    }
    if not fields:
        raise HTTPException(400, "No valid fields to update")
    if "due_at" in fields and fields["due_at"] is not None:
        fields["due_at"] = fields["due_at"].isoformat()
    sets = ", ".join(f"{k} = ?" for k in fields)
    vals = list(fields.values()) + [task_id]
    with get_db() as conn:
        conn.execute(f"UPDATE tasks SET {sets}, updated_at = CURRENT_TIMESTAMP WHERE id = ?", vals)
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Task not found")
    log_action("update", "task", task_id)
    return dict(row)


@router.post("/{task_id}/complete")
def complete_task(task_id: int):
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE tasks SET status = 'completed', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (task_id,),
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Task not found")
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    log_action("complete", "task", task_id)
    return dict(row)


@router.delete("/{task_id}")
def delete_task(task_id: int):
    with get_db() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Task not found")
    log_action("delete", "task", task_id)
    return {"status": "deleted"}


@router.get("/{task_id}/ical")
def task_ical(task_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Task not found")
    t = dict(row)
    prio_map = {"high": "1", "medium": "5", "low": "9"}
    status_map = {"active": "NEEDS-ACTION", "completed": "COMPLETED"}
    due = t["due_at"].replace("-", "").replace(":", "").replace(" ", "T")
    if len(due) == 8:
        due += "T000000"
    ics = (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//SahaayakSeva//Tasks//EN\r\n"
        "BEGIN:VTODO\r\n"
        f"UID:task-{t['id']}@sahaayakseva\r\n"
        f"SUMMARY:{_ics_escape(t['title'])}\r\n"
        f"DESCRIPTION:{_ics_escape(t['description'])}\r\n"
        f"DUE:{due}\r\n"
        f"PRIORITY:{prio_map.get(t['priority'], '5')}\r\n"
        f"STATUS:{status_map.get(t['status'], 'NEEDS-ACTION')}\r\n"
        "END:VTODO\r\n"
        "END:VCALENDAR\r\n"
    )
    return Response(content=ics, media_type="text/calendar",
                    headers={"Content-Disposition": f'attachment; filename="task-{task_id}.ics"'})
