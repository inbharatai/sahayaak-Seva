from fastapi import APIRouter, HTTPException
from models import ChatRequest, ChatResponse, MemoryCreate, MemoryResponse
from utils.ai import chat_completion, _sanitize_external
from utils.audit import log_action
from utils.vector_memory import LightweightVectorMemory
from database import get_db

_vmem = LightweightVectorMemory()

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("/", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        # Gather memory context
        context_parts = []
        if req.context:
            context_parts.append(req.context)

        try:
            with get_db() as conn:
                memories = conn.execute(
                    "SELECT key, value FROM memory ORDER BY updated_at DESC LIMIT 10"
                ).fetchall()
                if memories:
                    mem_text = "\n".join(
                        f"- {_sanitize_external(m['key'], max_chars=200)}: {_sanitize_external(m['value'], max_chars=500)}"
                        for m in memories
                    )
                    context_parts.append(f"User memories:\n{mem_text}")
        except Exception:
            pass  # DB may not be ready — proceed without memories

        # Vector memory search
        try:
            hits = _vmem.search("personal", req.message, top_k=4)
            if hits:
                remembered = "\n".join(
                    f"- {_sanitize_external(h['text'], max_chars=500)}" for h in hits
                )
                context_parts.append(f"Remembered facts:\n{remembered}")
        except Exception:
            pass

        context = "\n\n".join(context_parts) if context_parts else None
        safe_message = _sanitize_external(req.message, max_chars=4000)
        result = chat_completion(safe_message, context)

        # Store interaction in vector memory
        try:
            _vmem.add("personal", f"User: {req.message[:200]}")
        except Exception:
            pass

        try:
            log_action("chat", "chat", details=req.message[:200])
        except Exception:
            pass

        return ChatResponse(**result)
    except Exception:
        return ChatResponse(
            response="AI assistant temporarily unavailable. Please try again in a moment.",
            tokens_used=0,
        )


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


@router.get("/memory/search")
def search_memory(q: str = "", limit: int = 8):
    if not q:
        return {"results": []}
    limit = min(max(limit, 1), 20)
    results = _vmem.search("personal", q, top_k=limit)
    return {"results": results}
