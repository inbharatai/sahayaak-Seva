import os
import json
import tempfile
from datetime import date
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
from utils.ai import chat_completion, ai_complete, _sanitize_external, get_client, strip_markdown_for_speech
from utils.audit import log_action
from utils.sarvam import (
    speech_to_text as sarvam_stt,
    text_to_speech as sarvam_tts,
    is_available as sarvam_available,
    to_bcp47,
)
from database import get_db

router = APIRouter(prefix="/api/voice", tags=["Voice"])


# ── STT: Sarvam Saaras v3 → OpenAI Whisper fallback ─────────────────────────

@router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    """Transcribe audio using Sarvam Saaras v3 (primary) or OpenAI Whisper fallback."""
    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="File must be an audio file")

    content = await file.read()
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 25MB)")

    # 1) Try Sarvam Saaras v3 (India-first STT)
    if sarvam_available():
        result = sarvam_stt(
            audio_content=content,
            language="unknown",  # auto-detect
            filename=file.filename or "audio.wav",
        )
        if result["success"] and result["text"].strip():
            log_action("voice_transcribe", "voice", details="sarvam-saaras-v3")
            return {"text": result["text"], "engine": "sarvam-saaras-v3"}
        # Log Sarvam failure but continue to fallback
        if result.get("error"):
            import logging
            logging.getLogger("voice").warning("Sarvam STT fallback: %s", result["error"])

    # 2) OpenAI Whisper fallback (supports 99+ languages including all Indian languages)
    ai = get_client()
    if ai:
        tmp_path = None
        try:
            suffix = os.path.splitext(file.filename or "audio.webm")[1] or ".webm"
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name
            with open(tmp_path, "rb") as audio_file:
                whisper_result = ai.audio.transcriptions.create(
                    model="whisper-1", file=audio_file
                )
            text = whisper_result.text.strip()
            if text:
                log_action("voice_transcribe", "voice", details="openai-whisper")
                return {"text": text, "engine": "openai-whisper"}
        except Exception as exc:
            import logging
            logging.getLogger("voice").warning("OpenAI Whisper STT failed: %s", str(exc))
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    return {"text": "", "engine": "none", "error": "No STT engine available (configure SARVAM_API_KEY or OPENAI_API_KEY)"}


# ── TTS: Sarvam Bulbul v3 → OpenAI TTS-1 fallback ───────────────────────────


@router.post("/speak")
async def text_to_speech(text: str, lang: str = "en"):
    """Convert text to speech. Priority: Sarvam Bulbul v3 → OpenAI TTS-1."""
    if not text or len(text) > 5000:
        raise HTTPException(status_code=400, detail="Text must be 1-5000 characters")

    import base64

    # Strip markdown symbols so TTS engines don't narrate '#', '**', '-' etc.
    text = strip_markdown_for_speech(text)
    if not text:
        raise HTTPException(status_code=400, detail="Text is empty after formatting cleanup")

    # 1) Try Sarvam Bulbul v3 (India-first TTS, natural voices)
    #    Always attempt Sarvam first for all languages — if unsupported, it errors
    #    and we fall through to OpenAI TTS-1 seamlessly.
    if sarvam_available():
        result = sarvam_tts(text=text, lang=lang)
        if result["success"] and result["audio_base64"]:
            log_action("voice_speak", "voice", details="sarvam-bulbul-v3")
            return {
                "audio_base64": result["audio_base64"],
                "format": result["format"],
                "engine": "sarvam-bulbul-v3",
            }
        # Log Sarvam failure but continue to fallback
        if result.get("error"):
            import logging
            logging.getLogger("voice").warning("Sarvam TTS fallback: %s", result["error"])

    # 2) OpenAI TTS-1-HD fallback (multilingual — Hindi, Assamese, all 12 app languages)
    ai = get_client()
    if ai:
        try:
            response = ai.audio.speech.create(
                model="tts-1-hd",
                voice="nova",
                input=text[:4096],
            )
            audio_b64 = base64.b64encode(response.content).decode()
            log_action("voice_speak", "voice", details="openai-tts")
            return {"audio_base64": audio_b64, "format": "mp3", "engine": "openai-tts"}
        except Exception as exc:
            import logging
            logging.getLogger("voice").warning("OpenAI TTS failed: %s", str(exc))

    return {"audio_base64": "", "format": "", "engine": "none", "error": "No TTS engine available (configure SARVAM_API_KEY or OPENAI_API_KEY)"}


# ── Voice Ask (transcribe + AI answer) ───────────────────────────────────────

@router.post("/ask")
async def voice_ask(file: UploadFile = File(...)):
    """Transcribe audio question and return AI answer."""
    transcript_result = await transcribe_audio(file)
    text = transcript_result.get("text", "")

    if not text:
        return {"question": "", "answer": "Could not transcribe audio.", "transcript_engine": transcript_result.get("engine")}

    answer = chat_completion(text)

    return {
        "question": text,
        "answer": answer["response"],
        "transcript_engine": transcript_result.get("engine")
    }


# ── Conversation Recording (transcribe + AI summarize + auto-save) ───────────

_LANG_NAMES = {
    "en": "English", "hi": "Hindi", "bn": "Bengali", "ta": "Tamil",
    "te": "Telugu", "mr": "Marathi", "gu": "Gujarati", "kn": "Kannada",
    "ml": "Malayalam", "pa": "Punjabi", "as": "Assamese", "or": "Odia",
}

# Reverse BCP-47 to 2-letter code for Sarvam detected language
_BCP47_TO_LANG = {
    "en-IN": "en", "hi-IN": "hi", "bn-IN": "bn", "ta-IN": "ta",
    "te-IN": "te", "mr-IN": "mr", "gu-IN": "gu", "kn-IN": "kn",
    "ml-IN": "ml", "pa-IN": "pa", "od-IN": "or", "as-IN": "as",
}


@router.post("/conversation")
async def record_conversation(
    file: UploadFile = File(...),
    child_id: Optional[int] = Form(None),
    mother_id: Optional[int] = Form(None),
    worker_name: Optional[str] = Form(None),
    target_language: str = Form("en"),
):
    """
    Record a field conversation: transcribe audio via Sarvam Saaras v3,
    auto-detect language, AI-summarize with health insights, and auto-save as a report.
    """
    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(400, "File must be an audio file")

    content = await file.read()
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(400, "Audio too large (max 25MB)")

    # --- Step 1: Transcribe with language detection via Sarvam → OpenAI Whisper fallback ---
    transcript_text = ""
    detected_language = "unknown"
    engine = "none"

    if sarvam_available():
        result = sarvam_stt(
            audio_content=content,
            language="unknown",  # auto-detect
            filename=file.filename or "audio.webm",
        )
        if result["success"] and result["text"].strip():
            transcript_text = result["text"]
            # Convert Sarvam BCP-47 detected language to 2-letter code
            sarvam_lang = result.get("detected_language", "unknown")
            detected_language = _BCP47_TO_LANG.get(sarvam_lang, sarvam_lang)
            engine = "sarvam-saaras-v3"
        elif result.get("error"):
            import logging
            logging.getLogger("voice").warning("Sarvam STT failed in conversation: %s", result["error"])

    # Fallback to OpenAI Whisper if Sarvam unavailable or returned no text
    if not transcript_text:
        ai = get_client()
        if not ai:
            raise HTTPException(503, "No transcription service available (configure SARVAM_API_KEY or OPENAI_API_KEY)")
        tmp_path = None
        try:
            suffix = os.path.splitext(file.filename or "audio.webm")[1] or ".webm"
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name
            with open(tmp_path, "rb") as audio_file:
                whisper_result = ai.audio.transcriptions.create(
                    model="whisper-1", file=audio_file
                )
            transcript_text = whisper_result.text.strip()
            engine = "openai-whisper"
        except Exception as exc:
            raise HTTPException(500, f"Transcription failed: {str(exc)}")
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    if not transcript_text.strip():
        return {
            "transcript": "",
            "detected_language": detected_language,
            "summary": "No speech detected in the recording.",
            "report_id": None,
            "engine": engine,
        }

    # --- Step 2: Get context for the subject ---
    subject_context = ""
    subject_name = ""
    if child_id:
        with get_db() as conn:
            row = conn.execute("SELECT * FROM children WHERE id = ?", (child_id,)).fetchone()
            if row:
                r = dict(row)
                subject_name = r.get("name", "")
                subject_context = (
                    f"Child: {r.get('name', '')}, Age: {r.get('age_months', '')} months, "
                    f"Weight: {r.get('weight', '')} kg, Height: {r.get('height', '')} cm, "
                    f"Classification: {r.get('classification', '')}, Notes: {r.get('notes', '')}"
                )
    elif mother_id:
        with get_db() as conn:
            row = conn.execute("SELECT * FROM mothers WHERE id = ?", (mother_id,)).fetchone()
            if row:
                r = dict(row)
                subject_name = r.get("name", "")
                subject_context = (
                    f"Mother: {r.get('name', '')}, Age: {r.get('age', '')}, "
                    f"Risk: {r.get('risk_level', '')}, Due: {r.get('due_date', '')}, "
                    f"Health notes: {r.get('health_notes', '')}"
                )

    # --- Step 3: AI summarize the conversation (still uses OpenAI for reasoning) ---
    lang_name = _LANG_NAMES.get(target_language, "English")
    sanitized_transcript = _sanitize_external(transcript_text, max_chars=5000)

    summary_prompt = (
        f"Summarize this field conversation between a healthcare worker and family member in {lang_name}.\n\n"
        f"{'Subject context: ' + subject_context + chr(10) + chr(10) if subject_context else ''}"
        f"Transcript:\n{sanitized_transcript}\n\n"
        "Provide a structured summary with:\n"
        "1. **Key Discussion Points** — main topics discussed\n"
        "2. **Health Observations** — any health concerns, symptoms, or conditions mentioned\n"
        "3. **Action Items** — follow-up actions needed\n"
        "4. **Risk Flags** — any urgent concerns that need immediate attention\n"
        "Keep it concise and actionable."
    )

    summary = ai_complete(
        summary_prompt,
        system=(
            "You are a healthcare documentation assistant for Anganwadi workers in India. "
            "Summarize field conversations accurately, highlighting health-relevant information. "
            "Be concise, professional, and culturally sensitive."
        ),
        max_tokens=1500,
        temperature=0.2,
    )

    if not summary:
        summary = "AI summary unavailable."

    # --- Step 4: Auto-save as a report ---
    detected_lang_name = _LANG_NAMES.get(detected_language, detected_language)
    subject_label = f" — {subject_name}" if subject_name else ""
    report_title = f"Field Conversation{subject_label} ({detected_lang_name})"

    report_content = json.dumps({
        "type": "conversation",
        "transcript": transcript_text,
        "summary": summary,
        "detected_language": detected_language,
        "detected_language_name": detected_lang_name,
        "child_id": child_id,
        "mother_id": mother_id,
        "worker_name": worker_name,
        "engine": engine,
    }, ensure_ascii=False)

    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO reports (report_type, title, content, children_count, mothers_count,
               visits_count, worker_name, report_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            ("conversation", report_title, report_content,
             1 if child_id else 0, 1 if mother_id else 0,
             1, worker_name or "", str(date.today()))
        )
        report_id = cursor.lastrowid

    log_action("create_conversation", "report", entity_id=report_id,
               details=f"lang={detected_language}, child={child_id}, mother={mother_id}")

    return {
        "transcript": transcript_text,
        "detected_language": detected_language,
        "detected_language_name": detected_lang_name,
        "summary": summary,
        "report_id": report_id,
        "engine": engine,
    }
