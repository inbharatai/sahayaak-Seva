import os
import json
import tempfile
import logging
from datetime import date
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query
from typing import Optional
from utils.ai import chat_completion, ai_complete, _sanitize_external, get_client, get_groq_client, extract_from_transcript, translate_text
from utils.audit import log_action
from models import ExtractRequest
from database import get_db

router = APIRouter(prefix="/api/voice", tags=["Voice"])
logger = logging.getLogger("voice")


# ── Magic-byte validation for audio files ───────────────────────────────────
# Per CLAUDE.md: "file uploads must validate MIME type via content bytes, not headers"

_AUDIO_MAGIC_PATTERNS = [
    b'\x52\x49\x46\x46',           # WAV (RIFF/WAVE)
    b'\xFF\xFB',                    # MP3 frame sync (MPEG1 Layer3)
    b'\xFF\xF3',                    # MP3 frame sync (MPEG2 Layer3)
    b'\xFF\xF2',                    # MP3 frame sync variant
    b'\xFF\xFA',                    # MP3 frame sync (CBR)
    b'\xFF\xE3',                    # MP3 frame sync variant
    b'\x49\x44\x33',               # MP3 with ID3v2 tag
    b'\x1A\x45\xDF\xA3',           # WebM / Matroska (used by browsers for MediaRecorder)
    b'\x4F\x67\x67\x53',           # OGG (Ogg Vorbis / Opus)
    b'\x66\x4C\x61\x43',           # FLAC
    b'\x00\x00\x00\x18\x66\x74\x79\x70',  # M4A / AAC (ISO Base Media ftyp)
    b'\x00\x00\x00\x20\x66\x74\x79\x70',  # M4A variant
    b'\x00\x00\x00\x1C\x66\x74\x79\x70',  # M4A variant
    b'\x00\x00\x00\x1A\x66\x74\x79\x70',  # M4A variant
    b'\x47',                        # MPEG-TS (starts with 0x47 sync byte)
    b'\x4D\x54\x68\x64',           # MIDI (not audio, but sometimes mis-uploaded)
]

_SUPPORTED_STT_LANGUAGES = {"en", "hi", "bn"}
_LANGUAGE_NAMES = {"en": "English", "hi": "Hindi", "bn": "Bengali", "unknown": "Auto"}


def _is_valid_audio_bytes(content: bytes) -> bool:
    """
    Validate audio file by checking magic bytes in the first 8 bytes.
    Rejects non-audio files even if content-type header is spoofed.
    """
    if len(content) < 4:
        return False
    head = content[:8]
    for pattern in _AUDIO_MAGIC_PATTERNS:
        if head[:len(pattern)] == pattern:
            return True
    return False


def _normalize_stt_language(language: str | None) -> str | None:
    if language is None:
        return None

    normalized = language.strip().lower()
    if not normalized or normalized in {"unknown", "auto"}:
        return None

    primary = normalized.split("-", 1)[0].split("_", 1)[0]
    if primary not in _SUPPORTED_STT_LANGUAGES:
        raise HTTPException(status_code=400, detail="language must be one of: en, hi, bn, or unknown")

    return primary


# Substring fragments — if transcript CONTAINS any of these, treat as hallucination.
# These are YouTube/podcast filler phrases Whisper injects on silent/noisy audio.
_WHISPER_HALLUCINATION_FRAGMENTS = (
    "thanks for watching",
    "thank you for watching",
    "please subscribe",
    "like and subscribe",
    "like, share and subscribe",
    "subtitles by the amara.org",
    "subtitles by amara.org",
    "post in the q and a",
    "post in q and a",
    "post in the q&a",
    "questions or comments please post",
    "questions and comments please",
    "q and a section",
    "q&a section",
    "don't forget to subscribe",
    "see you in the next video",
    "see you next time",
    "thank you for listening",
    "thanks for listening",
    "this video is sponsored",
)

# Exact-match phrases (stand-alone short outputs Whisper emits on silence)
_WHISPER_HALLUCINATION_EXACT = {
    "music", "applause", "silence",
    "[music]", "[applause]", "[silence]",
    ".", "..", "...", "....", ".....",
}


def _is_hallucinated_transcript(text: str) -> bool:
    """
    Detect common Whisper hallucination patterns produced on silent/noisy audio.
    Returns True if the transcript is junk and should be discarded.
    """
    import re

    if not text:
        return False

    stripped = text.strip()
    if not stripped:
        return True

    lowered = stripped.lower()
    if lowered in _WHISPER_HALLUCINATION_EXACT:
        return True

    # YouTube/podcast filler fragments — substring match anywhere in transcript
    for fragment in _WHISPER_HALLUCINATION_FRAGMENTS:
        if fragment in lowered:
            return True

    # Strings of PURE punctuation (no letters AND no digits) — "!!!!!!!", "......", "?!?!?"
    # Digits are legitimate content (phone numbers, BP, sugar readings), so we only
    # reject strings that are exclusively non-alphanumeric characters.
    alnum_count = sum(1 for c in stripped if c.isalnum())
    if alnum_count == 0:
        return True

    # Short strings that are mostly punctuation with a stray digit ("!!!!!1", "..?1")
    # — kill only if the non-alnum ratio is dominant AND there are no letters.
    alpha_count = sum(1 for c in stripped if c.isalpha())
    if alpha_count == 0 and len(stripped) <= 10 and (len(stripped) - alnum_count) >= 3:
        return True

    # Same non-alphanumeric character repeated 5+ times with optional digit tail
    # ("!!!!!!!", "????1", "......") — but never match digit-only repeats like "9999999".
    if re.fullmatch(r"([^\w\s])\1{4,}[0-9]*", stripped):
        return True

    return False


def _postprocess_transcript(text: str) -> str:
    """
    Post-process transcript to fix common Whisper mistakes:
    - Filter out Whisper hallucinations on silent/noisy audio
    - Email addresses: "at" → "@", "dot" → ".", fix merged domains
    """
    import re

    if not text:
        return text

    if _is_hallucinated_transcript(text):
        return ""

    result = text

    # Order matters — apply more specific patterns first

    # 1. "word at domain dot tld" → "word@domain.tld"
    result = re.sub(
        r"(\w+)\s+at\s+(gmail|yahoo|hotmail|outlook|rediffmail|protonmail|icloud|aol|live|msn|ymail)\s+dot\s+(com|in|org|net)\b",
        r"\1@\2.\3",
        result,
        flags=re.IGNORECASE
    )

    # 2. "word at domain.tld" → "word@domain.tld"
    result = re.sub(
        r"(\w+)\s+at\s+(gmail|yahoo|hotmail|outlook|rediffmail|protonmail|icloud|aol|live|msn|ymail)\.(com|in|org|net)\b",
        r"\1@\2.\3",
        result,
        flags=re.IGNORECASE
    )

    # 3. "word at word dot tld" (generic domains)
    result = re.sub(
        r"(\w+)\s+at\s+(\w+)\s+dot\s+(com|in|org|net)\b",
        r"\1@\2.\3",
        result,
        flags=re.IGNORECASE
    )

    # 4. "word at word.tld" (generic domains)
    result = re.sub(
        r"(\w+)\s+at\s+(\w+)\.(com|in|org|net)\b",
        r"\1@\2.\3",
        result,
        flags=re.IGNORECASE
    )

    # 5. Fix merged email WITHOUT space: "usernamegmail.com" → "username@gmail.com"
    # Use word boundary and lookbehind to avoid re-matching valid emails
    result = re.sub(
        r"\b(\w+?)(gmail|yahoo|hotmail|outlook)\.(com|in|org|net)\b",
        r"\1@\2.\3",
        result,
        flags=re.IGNORECASE
    )

    # 6. Fix merged email WITH space: "username gmail.com" → "username@gmail.com"
    result = re.sub(
        r"\b(\w+)\s+(gmail|yahoo|hotmail|outlook)\.(com|in|org|net)\b",
        r"\1@\2.\3",
        result,
        flags=re.IGNORECASE
    )

    return result


# Full field-form vocabulary hints for Whisper — reduces hallucination by telling the model
# what words/phrases to expect. This is NOT constraining output, just guiding recognition.
_FIELD_FORM_PROMPT = """
This is a community health worker (RHA/ASHA) recording patient visit data in a field form.
Expected form fields with Bengali/Hindi/English variants:

1. RHA_Name / আরএইচএ নাম / आरएचए नाम — the health worker's name
2. RHA_Email / আরএইচএ ইমেইল / आरएचए ईमेल — the health worker's email address (e.g., "priya at gmail dot com" → priya@gmail.com)
3. Branch_Name / শাখার নাম / शाखा का नाम — clinic or branch name (e.g., Kalabari, Bengalpur)
3. Village_Name / গ্রামের নাম / गांव का नाम — village where patient lives
4. Household_Number / বাড়ি নম্বর / घर नंबर — house or household number
5. Patient_Name / রোগীর নাম / मरीज़ का नाम — full name of patient
6. Patient_Gender:
   - Male / পুরুষ / ছেলে / पुरुष / लड़का / आदमी
   - Female / মহিলা / মেয়ে / महिला / लड़की / औरत
   - Other / অন্য / তৃতীয় লিঙ্গ / अन्य / तीसरा लिंग
7. Patient_Age / বয়স / उम्र — age in years (e.g., "thirty years", "তিরিশ বছর", "तीस साल")
8. Patient_Mobile_Number / মোবাইল নম্বর / मोबाइल नंबर — 10-digit phone number
9. Present_Absent:
   - Present / উপস্থিত / আছে / हाजिर / मौजूद / है
   - Absent / অনুপস্থিত / নেই / गैरहाज़िर / नहीं है
10. Under_Treatment:
    - RHCF / আরএইচসিএফ / आरएचसीएफ
    - Others / অন্য চিকিৎসা / अन्य इलाज / दूसरा इलाज
    - No / চিকিৎসা নেই / इलाज नहीं
11. Aware_of_RHCF:
    - Yes / হ্যাঁ / জানে / हाँ / जानते हैं / पता है
    - No / না / জানে না / नहीं / नहीं जानते / पता नहीं
12. Patient_Illness / রোগ / অসুখ / बीमारी — diabetes, hypertension, fever, cough, etc.
13. Eye_Test:
    - Done/Yes / হ্যাঁ / করা হয়েছে / हाँ / किया गया
    - Not done/No / না / করা হয়নি / नहीं / नहीं किया
14. BP_Reading / বিপি / रक्तचाप — e.g., "120 over 80", "১২০/৮০", "120/80"
15. Sugar_Test / সুগার / शुगर — blood glucose in mg/dL (e.g., "140", "একশো চল্লিশ")
16. Proposed_Visit_Date / পরবর্তী ভিজিটের তারিখ / अगली विज़िट की तारीख़

CRITICAL INSTRUCTIONS:
- Only transcribe words you CLEARLY hear. If audio is unclear, SKIP that segment.
- NEVER invent, guess, or hallucinate words. Silence is better than fabrication.
- Code-switching (mixing Bengali/Hindi/English) is normal — transcribe as spoken.
- Proper nouns (names, places) should be transcribed as heard, using English letters.
- Format email addresses: "at gmail dot com" → "@gmail.com"
- Format phone numbers: group digits clearly
""".strip()

_SURVEY_PROMPT = """
This is a community health worker recording a structured health survey interview.
Expected content includes spoken questions and answers about:

1. Respondent identity — name, age, gender, family role
2. Location — village, ward, branch, community, beneficiary group
3. Health topics — symptoms, nutrition, vaccination, pregnancy, child care, sanitation, medicine use
4. Survey responses — question and answer pairs, yes/no answers, quantities, dates, follow-up needs
5. Key findings — problems raised, risks mentioned, requests for support, action items

CRITICAL INSTRUCTIONS:
- Only transcribe words you clearly hear.
- NEVER invent, guess, summarize, or hallucinate missing speech.
- Preserve question-and-answer wording as spoken.
- Code-switching between Bengali, Hindi, and English is normal.
- Keep names, places, phone numbers, dates, and measurements accurate.
- If a segment is unclear, skip it instead of fabricating text.
""".strip()

_FEEDBACK_PROMPT = """
This is a community health worker recording patient or beneficiary feedback.
Expected content includes spoken comments about:

1. Respondent identity — name, family member, patient, caregiver
2. Facility or service mentioned — clinic, camp, worker visit, medicine delivery, test, treatment
3. Satisfaction or dissatisfaction — what was good, what failed, complaints, delays, rude behavior, missing service
4. Requested improvements — follow-up, escalation, callback, revisit, additional support
5. Sentiment cues — positive, negative, mixed, urgent concerns

CRITICAL INSTRUCTIONS:
- Only transcribe words you clearly hear.
- NEVER invent, guess, summarize, or hallucinate missing speech.
- Preserve complaints, praise, and requests exactly as spoken.
- Code-switching between Bengali, Hindi, and English is normal.
- Keep names, places, service names, phone numbers, and dates accurate.
- If a segment is unclear, skip it instead of fabricating text.
""".strip()

_PRESCRIPTION_PROMPT = """
This is a doctor-patient consultation or prescription dictation being recorded for drafting a prescription.
Expected content includes:

1. Patient identity — name, age, sex, complaints, duration of illness
2. Symptoms and findings — fever, cough, pain, weakness, blood pressure, sugar, temperature, SPO2, pulse
3. Diagnosis or assessment — provisional diagnosis, differential, clinical impression
4. Medications — medicine names, strength, dosage, frequency, duration, route, instructions
5. Investigations and advice — lab tests, scans, follow-up date, referral, dietary advice, rest, precautions

CRITICAL INSTRUCTIONS:
- Only transcribe words you clearly hear.
- NEVER invent, guess, summarize, or hallucinate missing speech.
- Preserve medicine names, numbers, strengths, dates, and clinical values exactly.
- Code-switching between Bengali, Hindi, and English is normal.
- If medication spelling is uncertain, keep the closest heard form and do not fabricate a known brand.
- If a segment is unclear, skip it instead of fabricating text.
""".strip()

_GENERAL_TRANSCRIBE_PROMPT = """
This is a community health worker field recording.
Expected content may include health discussions, symptoms, survey answers, prescriptions, reminders, names, places, phone numbers, and visit notes.

CRITICAL INSTRUCTIONS:
- Only transcribe words you clearly hear.
- NEVER invent, guess, or hallucinate missing speech.
- Code-switching between Bengali, Hindi, and English is normal.
- Keep names, places, numbers, dates, and medical values accurate.
- If audio is unclear, skip that segment instead of fabricating text.
- When the speaker says an email address, format it correctly with @ and dots.
""".strip()


def _normalize_voice_context(context: str | None) -> str:
    normalized = (context or "").strip().lower().replace("-", "_")
    return {
        "patient_form": "patient_form",
        "field_form": "patient_form",
        "survey": "survey",
        "feedback": "feedback",
        "prescription": "prescription",
        "transcribe": "transcribe",
        "general": "transcribe",
    }.get(normalized, normalized)


def _resolve_transcription_prompt_context(mode: str | None, context: str | None) -> tuple[str, str]:
    normalized_context = _normalize_voice_context(context)
    normalized_mode = _normalize_voice_context(mode)

    if normalized_context in {"patient_form", "survey", "feedback", "prescription", "transcribe"}:
        return normalized_context, ""

    if normalized_mode in {"patient_form", "survey", "feedback", "prescription", "transcribe"}:
        return normalized_mode, (context or "").strip()

    return normalized_context or "transcribe", (context or "").strip()


def _build_whisper_prompt(
    language: str | None,
    translate_to_english: bool,
    context: str = "",
    context_hint: str = "",
) -> str:
    """
    Build a context-aware prompt for Whisper to reduce hallucination.
    
    Args:
        language: ISO 639-1 code (bn/hi/en) or None for auto-detect
        translate_to_english: Whether to translate output to English
        context: "patient_form" for field-form, empty for general transcription
    """
    normalized_context = _normalize_voice_context(context)

    if normalized_context == "patient_form":
        prompt_parts = [_FIELD_FORM_PROMPT]
    elif normalized_context == "survey":
        prompt_parts = [_SURVEY_PROMPT]
    elif normalized_context == "feedback":
        prompt_parts = [_FEEDBACK_PROMPT]
    elif normalized_context == "prescription":
        prompt_parts = [_PRESCRIPTION_PROMPT]
    else:
        prompt_parts = [_GENERAL_TRANSCRIBE_PROMPT]

    # Language guidance
    if language == "bn":
        prompt_parts.append("The primary spoken language is Bengali (Bangla).")
    elif language == "hi":
        prompt_parts.append("The primary spoken language is Hindi.")
    elif language == "en":
        prompt_parts.append("The primary spoken language is English.")

    if translate_to_english:
        prompt_parts.append(
            "Focus on accurate recognition of names, places, numbers, phone numbers, BP values, and branch or village names."
        )

    safe_context_hint = _sanitize_external(context_hint, max_chars=1200).strip() if context_hint else ""
    if safe_context_hint:
        prompt_parts.append(f"Additional recording context: {safe_context_hint}")
        prompt_parts.append("Use this only as vocabulary guidance. Do not add words that are not actually spoken in the audio.")

    return " ".join(prompt_parts)


def _translate_transcript_to_english(text: str, detected_language: str | None) -> str:
    if not text:
        return text

    language_code = (detected_language or "unknown").lower()
    if language_code == "en":
        return text

    result = translate_text(
        text,
        _LANGUAGE_NAMES.get(language_code, "Auto"),
        "English",
        quality_mode="literal",
    )
    translated = result.get("translated_text", "").strip()
    return translated or text


def _extract_detected_language(result, fallback_language: str | None) -> str:
    detected = getattr(result, "language", None)
    if detected:
        detected = detected.lower().split("-", 1)[0].split("_", 1)[0]
        if detected in _SUPPORTED_STT_LANGUAGES:
            return detected
    return fallback_language or "unknown"


# ── Helper: Whisper STT (Groq primary, OpenAI fallback) ─────────────────────

def _transcribe_with_whisper(
    content: bytes,
    filename: str = "audio.webm",
    language: str = "unknown",
    translate_to_english: bool = False,
    context: str = "",
    context_hint: str = "",
):
    """
    Transcribe audio bytes using Groq Whisper Large V3 (primary)
    with OpenAI Whisper-1 as fallback.

    Args:
        content: Raw audio bytes
        filename: Original filename (used for temp file extension)
        language: ISO 639-1 language code, or "unknown" / "auto" for auto-detection
        translate_to_english: When true, return an English transcript regardless of source language
        context: "patient_form" for field-form context with enhanced vocabulary hints

    Returns:
        (text, engine, detected_language) tuple.
    """
    suffix = os.path.splitext(filename)[1] or ".webm"
    whisper_lang = _normalize_stt_language(language)
    prompt = _build_whisper_prompt(whisper_lang, translate_to_english, context, context_hint)

    tmp_path = None
    engine_responded = False  # Track whether any STT engine returned output (even if filtered)
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        # --- Try Groq Whisper first with the higher-accuracy multilingual model ---
        groq = get_groq_client()
        if groq:
            try:
                with open(tmp_path, "rb") as audio_file:
                    kwargs = {
                        "model": "whisper-large-v3",
                        "file": audio_file,
                        "temperature": 0,
                        "prompt": prompt,
                    }
                    if whisper_lang:
                        kwargs["language"] = whisper_lang
                    kwargs["response_format"] = "verbose_json"
                    result = groq.audio.transcriptions.create(**kwargs)
                if result.text and result.text.strip():
                    engine_responded = True
                text = _postprocess_transcript(result.text.strip())
                if text:
                    detected = _extract_detected_language(result, whisper_lang)
                    if translate_to_english:
                        text = _translate_transcript_to_english(text, detected)
                    return text, "groq-whisper-large-v3", detected
            except Exception as exc:
                logger.warning("Groq Whisper failed: %s", str(exc))

        # --- Fallback: OpenAI Whisper ---
        ai = get_client()
        if ai:
            try:
                with open(tmp_path, "rb") as audio_file:
                    kwargs = {
                        "model": "whisper-1",
                        "file": audio_file,
                        "temperature": 0,
                        "prompt": prompt,
                    }
                    if whisper_lang:
                        kwargs["language"] = whisper_lang
                    kwargs["response_format"] = "verbose_json"
                    result = ai.audio.transcriptions.create(**kwargs)
                if result.text and result.text.strip():
                    engine_responded = True
                text = _postprocess_transcript(result.text.strip())
                if text:
                    detected = _extract_detected_language(result, whisper_lang)
                    if translate_to_english:
                        text = _translate_transcript_to_english(text, detected)
                    return text, "openai-whisper-1", detected
            except Exception as exc:
                logger.warning("OpenAI Whisper failed: %s", str(exc))

        # Engine responded but output was filtered → distinguish from "no engine configured"
        engine_label = "no_speech_detected" if engine_responded else "none"
        return "", engine_label, whisper_lang or "unknown"
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


# ── STT: Groq Whisper (primary) + OpenAI Whisper (fallback) ─────────────────

@router.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    language: str = Form("unknown"),
    translate_to_english: bool = Form(False),
    context: str = Form(""),
):
    """
    Transcribe audio using Groq Whisper Large V3 (primary) or OpenAI Whisper (fallback).
    
    Args:
        file: Audio file (webm, mp3, wav, etc.)
        language: ISO 639-1 code (bn/hi/en) or "unknown" for auto-detect
        translate_to_english: Translate non-English speech to English
        context: "patient_form" for field-form context with enhanced vocabulary hints
    """
    content = await file.read()

    # Magic-byte validation (CLAUDE.md hard rule: validate by content bytes, not headers)
    if not _is_valid_audio_bytes(content):
        raise HTTPException(status_code=400, detail="File must be a valid audio file")

    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 25MB)")

    text, engine, detected_language = _transcribe_with_whisper(
        content,
        file.filename or "audio.webm",
        language,
        translate_to_english=translate_to_english,
        context=context,
    )
    if text:
        log_action("voice_transcribe", "voice", details=f"{engine},ctx={context or 'general'}")
        return {
            "text": text,
            "engine": engine,
            "detected_language": detected_language,
            "translated_to_english": translate_to_english,
        }

    if engine == "no_speech_detected":
        return {
            "text": "",
            "engine": engine,
            "detected_language": detected_language,
            "error": "No clear speech detected. Audio may be silent, too noisy, or too short — please re-record.",
        }
    return {"text": "", "engine": "none", "error": "No STT engine available (configure GROQ_API_KEY or OPENAI_API_KEY)"}


# ── Voice Ask (transcribe + AI answer) ───────────────────────────────────────

@router.post("/ask")
async def voice_ask(file: UploadFile = File(...), language: str = Form("unknown")):
    """Transcribe audio question and return AI answer."""
    content = await file.read()

    # Magic-byte validation (CLAUDE.md hard rule: validate by content bytes, not headers)
    if not _is_valid_audio_bytes(content):
        raise HTTPException(status_code=400, detail="File must be a valid audio file")
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 25MB)")

    text, engine, _ = _transcribe_with_whisper(content, file.filename or "audio.webm", language)
    if not text:
        msg = (
            "No clear speech detected. Please re-record."
            if engine == "no_speech_detected"
            else "Could not transcribe audio."
        )
        return {"question": "", "answer": msg, "transcript_engine": engine}

    answer = chat_completion(text)

    return {
        "question": text,
        "answer": answer["response"],
        "transcript_engine": engine,
    }


# ── Conversation Recording (transcribe + AI summarize + auto-save) ───────────

_LANG_NAMES = {
    "en": "English", "hi": "Hindi", "bn": "Bengali",
}


@router.post("/conversation")
async def record_conversation(
    file: UploadFile = File(...),
    child_id: Optional[int] = Form(None),
    mother_id: Optional[int] = Form(None),
    worker_name: Optional[str] = Form(None),
    target_language: str = Form("en"),
    language: str = Form("unknown"),
    translate_to_english: bool = Form(True),
):
    """
    Record a field conversation: transcribe audio via OpenAI Whisper,
    AI-summarize with health insights, and auto-save as a report.
    """
    content = await file.read()

    # Magic-byte validation (CLAUDE.md hard rule: validate by content bytes, not headers)
    if not _is_valid_audio_bytes(content):
        raise HTTPException(400, "File must be a valid audio file")
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(400, "Audio too large (max 25MB)")

    # --- Step 1: Transcribe with Groq/OpenAI Whisper ---
    transcript_text = ""
    engine = "none"

    text, engine, detected_language = _transcribe_with_whisper(
        content,
        file.filename or "audio.webm",
        language,
        translate_to_english=translate_to_english,
    )
    if not text:
        raise HTTPException(503, "No transcription service available (configure GROQ_API_KEY or OPENAI_API_KEY)")
    transcript_text = text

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
            row = conn.execute("SELECT * FROM patients WHERE id = ?", (child_id,)).fetchone()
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
            row = conn.execute("SELECT * FROM patients WHERE id = ?", (mother_id,)).fetchone()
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
            "You are a healthcare documentation assistant for Community Health Workers in India. "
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


# ── Long-form Transcription (Groq/OpenAI Whisper) ────────────────────────────

@router.post("/transcribe-long")
async def transcribe_long_audio(
    file: UploadFile = File(...),
    language: str = Form("unknown"),
    translate_to_english: bool = Form(False),
    with_diarization: bool = Form(False),
    num_speakers: int = Form(2),
    mode: str = Form("transcribe"),
    context: str = Form(""),
):
    """
    Transcribe longer audio using Groq Whisper Large V3 Turbo (primary)
    or OpenAI Whisper (fallback). Max 25MB / ~15-20 min.
    Supports AI-assisted speaker diarization when with_diarization=True.
    """
    content = await file.read()

    # Magic-byte validation (CLAUDE.md hard rule: validate by content bytes, not headers)
    if not _is_valid_audio_bytes(content):
        raise HTTPException(400, "File must be a valid audio file")
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(400, "File too large (max 25MB)")

    prompt_context, prompt_context_hint = _resolve_transcription_prompt_context(mode, context)

    text, engine, detected_lang_model = _transcribe_with_whisper(
        content,
        file.filename or "audio.wav",
        language=language,
        translate_to_english=translate_to_english,
        context=prompt_context,
        context_hint=prompt_context_hint,
    )
    if not text:
        if engine == "no_speech_detected":
            raise HTTPException(
                400,
                "No clear speech detected. Audio may be silent, too noisy, or too short — please re-record.",
            )
        raise HTTPException(503, "No transcription service available. Configure GROQ_API_KEY or OPENAI_API_KEY.")
    # Use model-detected language when user did not specify one
    detected_language = detected_lang_model if language in ("unknown", "auto", "") else language

    segments = []

    # AI-assisted speaker diarization: use GPT to infer speaker turns from transcript content
    if with_diarization and text.strip():
        n = max(2, min(int(num_speakers), 5))  # clamp to 2-5 speakers
        safe_text = _sanitize_external(text, max_chars=12000)
        diarize_prompt = (
            f"The following is a transcription of a {n}-person conversation.\n"
            "Infer speaker turns based on content (questions vs. answers, different viewpoints, etc.).\n"
            f"Label speakers as Speaker 1 through Speaker {n}.\n"
            "Return a JSON array of segment objects — no markdown, no commentary:\n"
            '[{"speaker": "Speaker 1", "text": "...", "start": null, "end": null}]\n'
            "Keep each segment to 1-4 sentences. Preserve all text — do not paraphrase.\n\n"
            f"Transcript:\n{safe_text}"
        )
        raw = ai_complete(
            diarize_prompt,
            system="You are a speaker diarization assistant. Output only a valid JSON array.",
            temperature=0.1,
            max_tokens=4000,
        )
        if raw:
            import re as _re
            cleaned = _re.sub(r"^```(?:json)?\s*", "", raw, flags=_re.MULTILINE)
            cleaned = _re.sub(r"\s*```$", "", cleaned, flags=_re.MULTILINE).strip()
            try:
                parsed = json.loads(cleaned)
                if isinstance(parsed, list):
                    segments = [
                        {
                            "speaker": s.get("speaker", "Speaker 1"),
                            "text": s.get("text", ""),
                            "start": s.get("start"),
                            "end": s.get("end"),
                        }
                        for s in parsed
                        if isinstance(s, dict) and s.get("text", "").strip()
                    ]
            except (json.JSONDecodeError, ValueError):
                pass  # diarization failed — return plain transcript

    log_action(
        "voice_transcribe_long",
        "voice",
        details=f"{engine},mode={prompt_context},diarize={with_diarization}",
    )
    return {
        "job_id": "",
        "transcript": text,
        "segments": segments,
        "detected_language": detected_language,
        "engine": engine,
        "status": "completed",
    }


# ── Structured Extraction from Transcript ────────────────────────────────────

@router.post("/extract")
async def extract_from_voice_transcript(request: ExtractRequest):
    """
    Extract structured data from a conversation transcript.

    Modes:
      - survey: field survey Q&A, findings, follow-ups
      - feedback: patient sentiment, complaints, suggestions
      - prescription: medication draft, diagnosis, investigations (DRAFT only)
      - patient_form: patient field visit form with Bengali/Hindi normalization

    All outputs are editable — the frontend presents them for review before save.
    """
    sanitized_transcript = _sanitize_external(request.transcript, max_chars=15000)
    sanitized_context = _sanitize_external(request.context, max_chars=2000) if request.context else ""

    result = extract_from_transcript(
        transcript=sanitized_transcript,
        mode=request.mode,
        context=sanitized_context,
    )

    if not result["success"]:
        raise HTTPException(500, result.get("error", "Extraction failed"))

    log_action("voice_extract", "voice", details=f"mode={request.mode}")

    return {
        "extracted_data": result["extracted_data"],
        "workflow_type": result["workflow_type"],
        "confidence": result["confidence"],
        "editable": True,
    }


