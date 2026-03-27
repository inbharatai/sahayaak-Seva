import os
import json
import tempfile
from datetime import date
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
from utils.ai import chat_completion, get_client, ai_complete, _sanitize_external
from utils.audit import log_action
from database import get_db

router = APIRouter(prefix="/api/voice", tags=["Voice"])


@router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    """Transcribe audio using Whisper (via shared OpenAI client) or VOSK fallback."""
    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="File must be an audio file")

    content = await file.read()
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 25MB)")

    # Try Whisper using the shared OpenAI client
    ai = get_client()
    if ai:
        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name

            with open(tmp_path, "rb") as audio_file:
                transcript = ai.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
            text = transcript.text
            log_action("voice_transcribe", "voice", details="whisper")
            return {"text": text, "engine": "whisper"}
        except Exception:
            pass  # fall through to VOSK
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    # VOSK fallback (offline local model)
    try:
        import vosk
        import json
        import wave

        model_path = os.path.join(os.path.dirname(__file__), "..", "vosk-model")
        if not os.path.exists(model_path):
            return {"text": "", "engine": "vosk", "error": "VOSK model not found. Download a model to backend/vosk-model/"}

        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name

            model = vosk.Model(model_path)
            wf = wave.open(tmp_path, "rb")
            rec = vosk.KaldiRecognizer(model, wf.getframerate())
            rec.SetWords(True)

            results = []
            while True:
                data = wf.readframes(4000)
                if len(data) == 0:
                    break
                if rec.AcceptWaveform(data):
                    part = json.loads(rec.Result())
                    results.append(part.get("text", ""))
            final = json.loads(rec.FinalResult())
            results.append(final.get("text", ""))
            wf.close()
            text = " ".join(results).strip()
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

        log_action("voice_transcribe", "voice", details="vosk")
        return {"text": text, "engine": "vosk"}

    except ImportError:
        return {"text": "", "engine": "none", "error": "Neither Whisper API nor VOSK available"}


_GTTS_LANG_MAP = {
    "en": "en", "hi": "hi", "bn": "bn", "ta": "ta", "te": "te",
    "mr": "mr", "gu": "gu", "kn": "kn", "ml": "ml", "pa": "pa",
    "ur": "ur", "as": "as", "or": "or",
}


@router.post("/speak")
async def text_to_speech(text: str, lang: str = "en"):
    """Convert text to speech. Priority: OpenAI tts-1-hd → gTTS → Piper."""
    if not text or len(text) > 5000:
        raise HTTPException(status_code=400, detail="Text must be 1-5000 characters")

    import base64
    tts_lang = _GTTS_LANG_MAP.get(lang, "en")

    # 1) Try OpenAI tts-1-hd (natural, HD voice)
    ai = get_client()
    if ai:
        try:
            voice = "nova"  # natural female voice — works well for Indian languages
            response = ai.audio.speech.create(
                model="tts-1-hd",
                voice=voice,
                input=text,
            )
            audio_bytes = response.content
            audio_b64 = base64.b64encode(audio_bytes).decode()
            log_action("voice_speak", "voice", details="openai-tts-1-hd")
            return {"audio_base64": audio_b64, "format": "mp3", "engine": "openai-tts-1-hd"}
        except Exception:
            pass  # fall through to gTTS

    # 2) Try gTTS (reliable, multilingual, but robotic)
    try:
        from gtts import gTTS
        import io

        tts = gTTS(text=text, lang=tts_lang)
        buffer = io.BytesIO()
        tts.write_to_fp(buffer)
        buffer.seek(0)
        audio_b64 = base64.b64encode(buffer.read()).decode()

        log_action("voice_speak", "voice", details="gtts")
        return {"audio_base64": audio_b64, "format": "mp3", "engine": "gtts"}

    except ImportError:
        pass

    # 3) Try Piper TTS (local binary)
    try:
        import subprocess

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            process = subprocess.run(
                ["piper", "--model", "en_US-lessac-medium", "--output_file", tmp_path],
                input=text, capture_output=True, text=True, timeout=30
            )
            if process.returncode == 0:
                with open(tmp_path, "rb") as f:
                    audio_b64 = base64.b64encode(f.read()).decode()
                log_action("voice_speak", "voice", details="piper")
                return {"audio_base64": audio_b64, "format": "wav", "engine": "piper"}
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return {"audio_base64": "", "format": "", "engine": "none", "error": "No TTS engine available. Install gTTS: pip install gTTS"}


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


_LANG_NAMES = {
    "en": "English", "hi": "Hindi", "bn": "Bengali", "ta": "Tamil",
    "te": "Telugu", "mr": "Marathi", "gu": "Gujarati", "kn": "Kannada",
    "ml": "Malayalam", "pa": "Punjabi", "as": "Assamese", "or": "Odia", "ur": "Urdu",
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
    Record a field conversation: transcribe audio, auto-detect language,
    AI-summarize with health insights, and auto-save as a report.
    """
    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(400, "File must be an audio file")

    content = await file.read()
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(400, "Audio too large (max 25MB)")

    # --- Step 1: Transcribe with language detection ---
    ai = get_client()
    transcript_text = ""
    detected_language = "unknown"
    engine = "none"

    if ai:
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
                tmp.write(content)
                tmp_path = tmp.name

            with open(tmp_path, "rb") as audio_file:
                # Whisper auto-detects language
                transcript = ai.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    response_format="verbose_json",
                )
                transcript_text = transcript.text
                detected_language = getattr(transcript, 'language', 'unknown') or 'unknown'
                engine = "whisper"
        except Exception as e:
            raise HTTPException(500, f"Transcription failed: {str(e)}")
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
    else:
        raise HTTPException(503, "AI transcription service unavailable")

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

    # --- Step 3: AI summarize the conversation ---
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
