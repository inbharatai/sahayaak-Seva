from fastapi import APIRouter, HTTPException
from models import ChatRequest, ChatResponse, MemoryCreate, MemoryResponse
from utils.ai import chat_completion, _sanitize_external
from utils.audit import log_action
from database import get_db

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("/", response_model=ChatResponse)
def chat(req: ChatRequest):
    # Gather memory context
    context_parts = []
    if req.context:
        context_parts.append(req.context)

    with get_db() as conn:
        memories = conn.execute(
            "SELECT key, value FROM memory ORDER BY updated_at DESC LIMIT 10"
        ).fetchall()
        if memories:
            mem_text = "\n".join(f"- {m['key']}: {m['value']}" for m in memories)
            context_parts.append(f"User memories:\n{mem_text}")

    context = "\n\n".join(context_parts) if context_parts else None
    safe_message = _sanitize_external(req.message, max_chars=4000)
    result = chat_completion(safe_message, context)
    log_action("chat", "chat", details=req.message[:200])
    return ChatResponse(**result)


# --- Personal Memory ---
@router.get("/memory", response_model=list[MemoryResponse])
def list_memories():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM memory ORDER BY updated_at DESC").fetchall()
        return [dict(r) for r in rows]


@router.post("/memory", response_model=MemoryResponse)
def save_memory(mem: MemoryCreate):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM memory WHERE key = ?", (mem.key,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE memory SET value = ?, category = ?, updated_at = CURRENT_TIMESTAMP WHERE key = ?",
                (mem.value, mem.category, mem.key)
            )
        else:
            conn.execute(
                "INSERT INTO memory (key, value, category) VALUES (?, ?, ?)",
                (mem.key, mem.value, mem.category)
            )
        row = conn.execute("SELECT * FROM memory WHERE key = ?", (mem.key,)).fetchone()
        result = dict(row)
    log_action("save_memory", "memory", details=mem.key)
    return result


@router.delete("/memory/{memory_id}")
def delete_memory(memory_id: int):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM memory WHERE id = ?", (memory_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Memory not found")
        conn.execute("DELETE FROM memory WHERE id = ?", (memory_id,))
    log_action("delete_memory", "memory", entity_id=memory_id)
    return {"status": "deleted"}
