import os
import re
from uuid import uuid4
import json
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from utils.audit import log_action
from utils.ai import analyze_image_with_vision, _sanitize_external, get_client, VISION_SYSTEM, _with_retry
from database import get_db
from models import DocumentAnalysisUpdate, DocumentResponse

router = APIRouter(prefix="/api/ocr", tags=["OCR"])
UPLOAD_DIR = os.environ.get(
    "SAHAAYAK_UPLOAD_DIR",
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads", "documents"),
)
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


def _safe_filename(name: str) -> str:
    """Return a filesystem-safe filename with only alphanumerics, dots, and hyphens."""
    base = os.path.basename(name or "document")
    safe = re.sub(r"[^\w.\-]", "_", base)
    # Limit length to 80 chars before the UUID prefix
    return safe[:80]


# ── Category auto-detection mapping ──────────────────────────────────────────

# Map keywords found in a document_type string to specialised prompt categories.
_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "aadhaar": ["aadhaar", "aadhar", "uid", "unique identification"],
    "ration_card": ["ration card", "ration", "fair price", "pds", "nfsa"],
    "health_record": [
        "health", "medical", "immunization", "immunisation", "vaccination",
        "growth chart", "mcp card", "anc", "prescription", "lab report",
        "discharge", "hospital", "anganwadi", "beneficiary card",
    ],
    "birth_cert": ["birth certificate", "birth registration", "birth"],
    "scheme_form": ["application form", "scheme form", "enrollment form", "scheme application"],
}


def _auto_detect_category(analysis: dict) -> str:
    """Infer a specialised prompt category from a general-pass AI analysis.

    Looks at document_type and main_subject fields.  Returns a specialised
    category string if a match is found, otherwise 'general'.
    """
    if not isinstance(analysis, dict):
        return "general"
    text = " ".join([
        str(analysis.get("document_type", "") or ""),
        str(analysis.get("main_subject", "") or ""),
    ]).lower()
    for category, keywords in _CATEGORY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return category
    return "general"


def build_document_response(row: dict):
    payload = dict(row)
    analysis = None
    review_reasons: list[str] = []
    review_status = str(payload.get("review_status") or "").strip().lower() or "not_required"
    if payload.get("ai_analysis"):
        try:
            analysis = json.loads(payload["ai_analysis"])
        except (TypeError, ValueError, json.JSONDecodeError):
            review_reasons.append("invalid_ai_analysis_json")

    if isinstance(analysis, dict):
        review_meta = analysis.get("_review") if isinstance(analysis.get("_review"), dict) else {}
        doctor_review_meta = analysis.get("_doctor_review") if isinstance(analysis.get("_doctor_review"), dict) else {}
        if review_meta.get("status") == "reviewed" or (review_status == "reviewed" and doctor_review_meta):
            review_reasons = []
        else:
            confidence = str(analysis.get("confidence") or "").strip().lower()
            if confidence and confidence != "high":
                review_reasons.append("low_ai_confidence")
            if analysis.get("flags"):
                review_reasons.append("document_flags_present")
            readable = analysis.get("readable_text") or analysis.get("raw_text")
            if not readable:
                review_reasons.append("missing_readable_text")
            if payload.get("category") == "general":
                review_reasons.append("generic_category")
    elif not payload.get("extracted_text"):
        review_reasons.append("missing_extracted_text")

    payload["review_status"] = review_status
    payload["download_url"] = f"/api/ocr/documents/{payload['id']}/download"
    payload["requires_review"] = review_status != "reviewed" and (len(review_reasons) > 0 or review_status == "pending_review")
    payload["review_reasons"] = review_reasons
    payload.pop("stored_path", None)
    return payload


# ── PDF / image helper utilities ──────────────────────────────────────────────

def _extract_pdf_text(content: bytes) -> str:
    """Extract text from a text-based PDF using pypdf. Returns empty string if none found."""
    try:
        import pypdf
        import io as _io
        reader = pypdf.PdfReader(_io.BytesIO(content))
        parts = []
        for page in reader.pages[:20]:  # cap at 20 pages
            page_text = page.extract_text()
            if page_text:
                parts.append(page_text.strip())
        return "\n\n".join(parts)
    except Exception:
        return ""


def _extract_pdf_first_page_as_image(content: bytes) -> bytes | None:
    """
    Render the first page of a PDF as a JPEG image for GPT-4o Vision analysis.
    Tries PyMuPDF first (renders any PDF at 2× resolution), then falls back to
    extracting the largest embedded image via pypdf (works for scanned PDFs).
    Returns None if rendering is not possible.
    """
    # Method 1: PyMuPDF — best quality, works for text and scanned PDFs
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=content, filetype="pdf")
        if len(doc) > 0:
            page = doc.load_page(0)
            mat = fitz.Matrix(2.0, 2.0)  # 2× zoom for higher resolution
            pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
            return bytes(pix.tobytes("jpeg"))
    except ImportError:
        pass
    except Exception:
        pass

    # Method 2: Extract the largest embedded image from page 0 (scanned PDFs)
    try:
        import pypdf
        import io as _io
        reader = pypdf.PdfReader(_io.BytesIO(content))
        if reader.pages:
            images = list(reader.pages[0].images)
            if images:
                best = max(images, key=lambda img: len(img.data))
                return best.data
    except Exception:
        pass

    return None


def _analyze_pdf_text_with_ai(text: str, category: str) -> str | None:
    """
    Analyze extracted PDF text using GPT-4o and return a structured JSON string.
    Returns None if AI is unavailable or analysis fails.
    """
    import json as _json
    ai = get_client()
    if not ai or not text.strip():
        return None

    safe_text = text[:7000]
    prompt = (
        f"You are analysing extracted text from a government document (category: {category}).\n"
        "Extract all information and return ONLY a single valid JSON object with these keys:\n"
        "{\n"
        '  "document_type": "<identify the document type>",\n'
        '  "language": "<primary language>",\n'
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
        '  "readable_text": "<exact extracted text formatted cleanly>",\n'
        '  "action_for_worker": "<recommended next step for Community Health Worker>",\n'
        '  "summary": "<2-3 sentence plain-language summary>"\n'
        "}\n\n"
        f"Document text:\n{safe_text}"
    )
    try:
        resp = _with_retry(lambda: ai.chat.completions.create(
            model="gpt-4.1-nano",
            messages=[
                {"role": "system", "content": VISION_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            max_tokens=2000,
            temperature=0.1,
        ))
        raw = resp.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
        if raw.endswith("```"):
            raw = raw.rsplit("```", 1)[0]
        raw = raw.strip()
        parsed = _json.loads(raw)
        return _json.dumps(parsed, ensure_ascii=False)
    except Exception:
        return None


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
    ai_analysis_json: str | None = None

    try:
        # ── OCR + ANALYSIS (GPT-4o Vision as primary engine, no Tesseract) ────────
        if is_pdf:
            # Path 1: text-based PDF — pypdf extraction then GPT-4o analysis
            pdf_text = _extract_pdf_text(content)
            if pdf_text.strip():
                extracted_text = _sanitize_external(pdf_text, max_chars=8000)
                ai_analysis_json = _analyze_pdf_text_with_ai(extracted_text, category)
            else:
                # Path 2: scanned/image PDF — render first page and run GPT-4o Vision
                page_image = _extract_pdf_first_page_as_image(content)
                if page_image:
                    vision_result = analyze_image_with_vision(page_image, "image/jpeg", category)
                    if vision_result.get("success") and vision_result.get("analysis"):
                        ai_analysis_json = json.dumps(vision_result["analysis"], ensure_ascii=False)
                        if isinstance(vision_result["analysis"], dict):
                            raw_text = vision_result["analysis"].get("readable_text", "") or ""
                            extracted_text = _sanitize_external(raw_text, max_chars=8000)
        else:
            # Image — GPT-4o Vision is the sole OCR + analysis engine
            vision_result = analyze_image_with_vision(
                image_bytes=content,
                mime_type=effective_mime,
                category=category,
            )
            if vision_result.get("success") and vision_result.get("analysis"):
                # Auto-detect: if user said "general", check if we can use a specialised prompt
                if category == "general" and isinstance(vision_result["analysis"], dict):
                    detected = _auto_detect_category(vision_result["analysis"])
                    if detected != "general":
                        category = detected
                        # Re-run with the specialised prompt for richer field extraction
                        specialised = analyze_image_with_vision(
                            image_bytes=content, mime_type=effective_mime, category=detected,
                        )
                        if specialised.get("success") and specialised.get("analysis"):
                            vision_result = specialised
                ai_analysis_json = json.dumps(vision_result["analysis"], ensure_ascii=False)
                if isinstance(vision_result["analysis"], dict):
                    raw_text = vision_result["analysis"].get("readable_text", "") or ""
                    extracted_text = _sanitize_external(raw_text, max_chars=8000)
            elif vision_result.get("raw"):
                raw_text = vision_result["raw"]
                extracted_text = _sanitize_external(raw_text, max_chars=8000)
                ai_analysis_json = json.dumps({"raw_text": extracted_text}, ensure_ascii=False)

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
    except Exception:
        # Ensure no orphaned file is left on disk if the DB insert or analysis fails
        try:
            os.remove(stored_path)
        except OSError:
            pass
        raise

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
        file_bytes = f.read()

    ai_analysis_json: str | None = None
    extracted_text = ""
    if mime_type == "application/pdf":
        pdf_text = _extract_pdf_text(file_bytes)
        if pdf_text.strip():
            extracted_text = _sanitize_external(pdf_text, max_chars=8000)
            ai_analysis_json = _analyze_pdf_text_with_ai(extracted_text, category)
        else:
            page_image = _extract_pdf_first_page_as_image(file_bytes)
            if page_image:
                vision_result = analyze_image_with_vision(page_image, "image/jpeg", category)
                if vision_result.get("success") and vision_result.get("analysis"):
                    ai_analysis_json = json.dumps(vision_result["analysis"], ensure_ascii=False)
                    if isinstance(vision_result["analysis"], dict):
                        raw_text = vision_result["analysis"].get("readable_text", "") or ""
                        extracted_text = _sanitize_external(raw_text, max_chars=8000)
    else:
        vision_result = analyze_image_with_vision(
            image_bytes=file_bytes,
            mime_type=mime_type,
            category=category,
        )
        if vision_result.get("success") and vision_result.get("analysis"):
            # Auto-detect: if category is "general", check for a more specific match
            if category == "general" and isinstance(vision_result["analysis"], dict):
                detected = _auto_detect_category(vision_result["analysis"])
                if detected != "general":
                    category = detected
                    specialised = analyze_image_with_vision(
                        image_bytes=file_bytes, mime_type=mime_type, category=detected,
                    )
                    if specialised.get("success") and specialised.get("analysis"):
                        vision_result = specialised
            ai_analysis_json = json.dumps(vision_result["analysis"], ensure_ascii=False)
            if isinstance(vision_result["analysis"], dict):
                raw_text = vision_result["analysis"].get("readable_text", "") or ""
                extracted_text = _sanitize_external(raw_text, max_chars=8000)
        elif vision_result.get("raw"):
            extracted_text = _sanitize_external(vision_result["raw"], max_chars=8000)
            ai_analysis_json = json.dumps(
                {"raw_text": extracted_text, "error": vision_result.get("error")},
                ensure_ascii=False,
            )

    with get_db() as conn:
        conn.execute(
            "UPDATE documents SET ai_analysis = ?, extracted_text = ?, category = ? WHERE id = ?",
            (ai_analysis_json, extracted_text, category, doc_id),
        )
        updated_row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()

    log_action("reanalyze_document", "document", entity_id=doc_id)
    return build_document_response(dict(updated_row))


@router.put("/documents/{doc_id}/analysis", response_model=DocumentResponse)
def update_document_analysis(doc_id: int, update: DocumentAnalysisUpdate):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")

        analysis = dict(update.analysis)
        analysis["_review"] = {
            "status": "reviewed" if update.reviewed else "pending",
            "edited_fields": update.edited_fields,
        }
        ai_analysis_json = json.dumps(analysis, ensure_ascii=False)
        extracted_text = row["extracted_text"]
        if isinstance(analysis.get("readable_text"), str) and analysis["readable_text"].strip():
            extracted_text = _sanitize_external(analysis["readable_text"], max_chars=8000)

        conn.execute(
            "UPDATE documents SET ai_analysis = ?, extracted_text = ? WHERE id = ?",
            (ai_analysis_json, extracted_text, doc_id),
        )
        updated_row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()

    log_action("update_document_analysis", "document", entity_id=doc_id, details=",".join(update.edited_fields) or "reviewed")
    return build_document_response(dict(updated_row))


@router.post("/ai-assist")
def ai_assist(req: dict):
    from utils.ai import ai_complete, _sanitize_external
    action = req.get("action", "rewrite")
    text = _sanitize_external(req.get("text", ""), max_chars=8000)
    prompt_text = _sanitize_external(req.get("prompt", ""), max_chars=1000)

    if not text:
        raise HTTPException(400, "Text is required")
    if action not in ("rewrite", "correct", "write"):
        raise HTTPException(400, "Action must be rewrite, correct, or write")

    prompts = {
        "rewrite": f"Rewrite the following text to be clearer and more professional:\n\n{text}",
        "correct": f"Correct grammar, spelling, and punctuation. Only return the corrected text:\n\n{text}",
        "write": f"Write a document based on this prompt: {prompt_text}\n\nReference material:\n{text}",
    }

    result = ai_complete(
        prompts[action],
        system="You are a professional document assistant for Indian government field workers. Output only the result.",
    )
    if not result:
        raise HTTPException(503, "AI unavailable")

    log_action("ai_assist", "document", details=f"action={action}")
    return {"result": result}
