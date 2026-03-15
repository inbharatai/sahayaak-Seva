import os
import re
from uuid import uuid4
import json
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from utils.audit import log_action
from utils.ai import analyze_image_with_vision, _sanitize_external
from database import get_db
from models import DocumentResponse

router = APIRouter(prefix="/api/ocr", tags=["OCR"])
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads", "documents")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Allowed MIME types for upload — images and PDFs
_ALLOWED_MIME_TYPES = {
    "image/jpeg", "image/png", "image/gif", "image/webp", "image/bmp",
    "application/pdf",
}

# Magic-byte signatures for supported types
_MAGIC = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG": "image/png",
    b"GIF87a": "image/gif",
    b"GIF89a": "image/gif",
    # Note: RIFF is only WebP if bytes 8-12 == "WEBP"; handled in _detect_mime_from_bytes
    b"%PDF": "application/pdf",
    b"BM": "image/bmp",
}


def _detect_mime_from_bytes(data: bytes) -> str | None:
    """Detect MIME type from first bytes; return None if unrecognized."""
    # WebP: RIFF header + "WEBP" at offset 8 (distinguishes from AVI/WAV)
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    for sig, mime in _MAGIC.items():
        if data[:len(sig)] == sig:
            return mime
    return None


# Tesseract language string — graceful fallback if certain packs are absent
_TESSERACT_PRIMARY = "eng+hin+tam+tel+kan+mal+mar+guj+ben+pan"
_TESSERACT_FALLBACK = "eng+hin"


def _safe_filename(name: str) -> str:
    """Return a filesystem-safe filename with only alphanumerics, dots, and hyphens."""
    base = os.path.basename(name or "document")
    safe = re.sub(r"[^\w.\-]", "_", base)
    # Limit length to 80 chars before the UUID prefix
    return safe[:80]


def build_document_response(row: dict):
    payload = dict(row)
    payload["download_url"] = f"/api/ocr/documents/{payload['id']}/download"
    payload.pop("stored_path", None)
    return payload


@router.post("/scan")
async def scan_document(
    file: UploadFile = File(...),
    category: str = "general",
    related_mother_id: int = None,
    related_child_id: int = None
):
    """Scan document image or PDF and extract text using OCR + AI vision."""
    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 15MB)")

    # Validate content type via magic bytes (not just the claimed Content-Type header)
    detected_mime = _detect_mime_from_bytes(content)
    claimed_mime = (file.content_type or "").lower().strip()
    if detected_mime is None or detected_mime not in _ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload a JPEG, PNG, WebP, GIF, BMP, or PDF."
        )
    # Use the validated magic-byte MIME rather than trusting the client header
    effective_mime = detected_mime

    safe_name = _safe_filename(file.filename or "scan-document")
    stored_filename = f"{uuid4().hex}_{safe_name}"
    stored_path = os.path.join(UPLOAD_DIR, stored_filename)
    with open(stored_path, "wb") as output:
        output.write(content)

    extracted_text = ""
    is_pdf = effective_mime == "application/pdf"

    # ── TEXT EXTRACTION ───────────────────────────────────────────────────────
    if is_pdf:
        # Path 1: text-based PDF (most government circulars/notices)
        try:
            import pypdf
            import io as _io
            pdf_reader = pypdf.PdfReader(_io.BytesIO(content))
            parts = []
            for page in pdf_reader.pages[:20]:  # cap at 20 pages
                page_text = page.extract_text()
                if page_text:
                    parts.append(page_text.strip())
            extracted_text = "\n\n".join(parts)
        except ImportError:
            pass
        except Exception:
            pass
    else:
        # Path 2: image — try expanded multilingual Tesseract, fall back to eng+hin
        try:
            import pytesseract
            from PIL import Image
            import io as _io

            image = Image.open(_io.BytesIO(content))
            try:
                extracted_text = pytesseract.image_to_string(image, lang=_TESSERACT_PRIMARY)
            except Exception:
                try:
                    extracted_text = pytesseract.image_to_string(image, lang=_TESSERACT_FALLBACK)
                except Exception:
                    pass
        except ImportError:
            pass  # pytesseract optional — AI vision will still run
        except Exception:
            pass

    # Sanitize extracted text before it flows into AI prompts
    if extracted_text:
        extracted_text = _sanitize_external(extracted_text, max_chars=8000)

    # ── AI VISION ANALYSIS ────────────────────────────────────────────────────
    # For PDFs: use extracted text in a summarization prompt.
    # For images: pass image bytes to GPT-4o Vision.
    ai_analysis_json: str | None = None
    try:
        if is_pdf and extracted_text:
            from utils.ai import get_client, SYSTEM_PROMPT, _with_retry
            ai = get_client()
            if ai:
                safe_text = extracted_text[:6000]
                pdf_prompt = (
                    f"This is the extracted text from a government PDF document. "
                    f"Category hint: {category}.\n\n"
                    f"Analyse it and return ONLY a single valid JSON object with these keys:\n"
                    '{\n'
                    '  "document_type": "<identify the type>",\n'
                    '  "language": "<primary language detected>",\n'
                    '  "main_subject": "<what this document is about>",\n'
                    '  "key_fields": {},\n'
                    '  "all_names": [],\n'
                    '  "all_dates": [],\n'
                    '  "all_reference_numbers": [],\n'
                    '  "eligibility": null,\n'
                    '  "deadlines": [],\n'
                    '  "scheme_names": [],\n'
                    '  "confidence": "High",\n'
                    '  "relevant_schemes": [],\n'
                    '  "action_for_worker": "<recommended next step>",\n'
                    '  "summary": "<2-3 sentence summary>"\n'
                    '}\n\n'
                    f"Document text:\n{safe_text}"
                )
                import json as _json
                try:
                    resp = _with_retry(lambda: ai.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": pdf_prompt},
                        ],
                        max_tokens=1500,
                        temperature=0.1,
                    ))
                    raw = resp.choices[0].message.content.strip()
                    if raw.startswith("```"):
                        raw = raw.split("\n", 1)[-1]
                    if raw.endswith("```"):
                        raw = raw.rsplit("```", 1)[0]
                    raw = raw.strip()
                    parsed = _json.loads(raw)
                    ai_analysis_json = _json.dumps(parsed, ensure_ascii=False)
                except Exception:
                    pass
        else:
            vision_result = analyze_image_with_vision(
                image_bytes=content,
                mime_type=effective_mime,
                category=category,
            )
            if vision_result.get("success") and vision_result.get("analysis"):
                ai_analysis_json = json.dumps(vision_result["analysis"], ensure_ascii=False)
                if not extracted_text:
                    extracted_text = vision_result["analysis"].get("readable_text", "")
                    if extracted_text:
                        from utils.ai import _sanitize_external
                        extracted_text = _sanitize_external(extracted_text, max_chars=8000)
            elif vision_result.get("raw"):
                ai_analysis_json = json.dumps(
                    {"raw_text": vision_result["raw"], "error": vision_result.get("error")},
                    ensure_ascii=False,
                )
    except Exception:
        pass  # vision/AI failure is non-fatal

    # Save document record (ensure ai_analysis column exists)
    with get_db() as conn:
        from database import ensure_column
        ensure_column(conn, "documents", "ai_analysis", "TEXT")
        cursor = conn.execute(
            "INSERT INTO documents (filename, file_type, extracted_text, category, stored_path, related_mother_id, related_child_id, ai_analysis) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (safe_name, effective_mime, extracted_text, category, stored_path, related_mother_id, related_child_id, ai_analysis_json)
        )
        doc_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()

    log_action("ocr_scan", "document", entity_id=doc_id, details=safe_name)

    return build_document_response(dict(row))


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
        return [build_document_response(dict(r)) for r in rows]


@router.get("/documents/{doc_id}", response_model=DocumentResponse)
def get_document(doc_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        return build_document_response(dict(row))


@router.get("/documents/{doc_id}/download")
def download_document(doc_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT filename, file_type, stored_path FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")

    stored_path = row["stored_path"]
    if not stored_path or not os.path.exists(stored_path):
        raise HTTPException(status_code=404, detail="Stored document file not found")

    media_type = row["file_type"] or "application/octet-stream"
    return FileResponse(stored_path, media_type=media_type, filename=row["filename"])


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT stored_path FROM documents WHERE id = ?", (doc_id,)).fetchone()
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        if row and row["stored_path"] and os.path.exists(row["stored_path"]):
            try:
                os.remove(row["stored_path"])
            except OSError:
                pass
    log_action("delete_document", "document", entity_id=doc_id)
    return {"status": "deleted"}


@router.post("/documents/{doc_id}/analyze", response_model=DocumentResponse)
def reanalyze_document(doc_id: int):
    """Re-run AI vision analysis on an already-stored document image."""
    with get_db() as conn:
        from database import ensure_column
        ensure_column(conn, "documents", "ai_analysis", "TEXT")
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        stored_path = row["stored_path"]
        category = row["category"] or "general"
        mime_type = row["file_type"] or "image/jpeg"

    if not stored_path or not os.path.exists(stored_path):
        raise HTTPException(status_code=404, detail="Original image file not found on disk")

    with open(stored_path, "rb") as f:
        image_bytes = f.read()

    vision_result = analyze_image_with_vision(
        image_bytes=image_bytes,
        mime_type=mime_type,
        category=category,
    )

    ai_analysis_json: str | None = None
    if vision_result.get("success") and vision_result.get("analysis"):
        ai_analysis_json = json.dumps(vision_result["analysis"], ensure_ascii=False)
        if not row["extracted_text"]:
            new_text = vision_result["analysis"].get("readable_text", "")
            if new_text:
                from utils.ai import _sanitize_external
                new_text = _sanitize_external(new_text, max_chars=8000)
                with get_db() as conn:
                    conn.execute("UPDATE documents SET extracted_text = ? WHERE id = ?", (new_text, doc_id))
    elif vision_result.get("raw"):
        ai_analysis_json = json.dumps(
            {"raw_text": vision_result["raw"], "error": vision_result.get("error")},
            ensure_ascii=False,
        )

    with get_db() as conn:
        conn.execute(
            "UPDATE documents SET ai_analysis = ? WHERE id = ?",
            (ai_analysis_json, doc_id),
        )
        updated_row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()

    log_action("reanalyze_document", "document", entity_id=doc_id)
    return build_document_response(dict(updated_row))
