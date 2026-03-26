import json
import hashlib
import math
import logging
from database import get_db

logger = logging.getLogger("sahaayak.vmem")


class LightweightVectorMemory:
    def _embed(self, text: str) -> list[float]:
        """Embed text. Uses OpenAI embeddings if available, SHA1 fallback otherwise."""
        try:
            from utils.ai import get_client
            ai = get_client()
            if ai:
                resp = ai.embeddings.create(model="text-embedding-3-small", input=text[:500])
                return resp.data[0].embedding
        except Exception:
            pass
        return self._sha1_embed(text)

    def _sha1_embed(self, text: str) -> list[float]:
        """Deterministic 64-dim pseudo-embedding from SHA1 hash."""
        h = hashlib.sha1(text.lower().strip().encode()).hexdigest()
        raw = [int(h[i:i+2], 16) / 127.5 - 1.0 for i in range(0, min(len(h), 128), 2)]
        while len(raw) < 64:
            raw.append(0.0)
        norm = math.sqrt(sum(x*x for x in raw)) or 1.0
        return [x / norm for x in raw[:64]]

    def _cosine(self, a: list[float], b: list[float]) -> float:
        if len(a) != len(b):
            return 0.0
        dot = sum(x*y for x, y in zip(a, b))
        na = math.sqrt(sum(x*x for x in a)) or 1.0
        nb = math.sqrt(sum(x*x for x in b)) or 1.0
        return dot / (na * nb)

    def add(self, namespace: str, text: str, metadata: dict = None):
        try:
            vec = self._embed(text)
            with get_db() as conn:
                conn.execute(
                    "INSERT INTO vector_memory (namespace, text, vector, metadata) VALUES (?, ?, ?, ?)",
                    (namespace, text[:1000], json.dumps(vec), json.dumps(metadata or {})),
                )
        except Exception as e:
            logger.warning("Vector memory add failed: %s", e)

    def search(self, namespace: str, query: str, top_k: int = 5) -> list[dict]:
        try:
            q_vec = self._embed(query)
            with get_db() as conn:
                rows = conn.execute(
                    "SELECT text, vector, metadata FROM vector_memory WHERE namespace = ? ORDER BY id DESC LIMIT 500",
                    (namespace,),
                ).fetchall()

            scored = []
            for row in rows:
                vec = json.loads(row["vector"])
                score = self._cosine(q_vec, vec)
                if score > 0.3:
                    scored.append({
                        "text": row["text"],
                        "score": round(score, 4),
                        "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
                    })

            scored.sort(key=lambda x: x["score"], reverse=True)
            return scored[:top_k]
        except Exception as e:
            logger.warning("Vector memory search failed: %s", e)
            return []
