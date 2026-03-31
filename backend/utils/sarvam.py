"""
Sarvam AI Service Module
========================
Dedicated provider layer for Sarvam AI APIs (India-first speech & language).

Provides:
  - TTS  via Bulbul v3   (text-to-speech)
  - STT  via Saaras v3   (speech-to-text)
  - Translation via Mayura v1 / sarvam-translate v1

All functions return structured dicts and never raise — errors are captured
in the response so callers can fall back gracefully.

Environment variables:
  SARVAM_API_KEY        — required (from dashboard.sarvam.ai)
  SARVAM_BASE_URL       — optional, default https://api.sarvam.ai
  SARVAM_TTS_MODEL      — optional, default bulbul:v3
  SARVAM_STT_MODEL      — optional, default saaras:v3
  SARVAM_TRANSLATE_MODEL — optional, default mayura:v1
"""

import os
import base64
import logging
import time
from typing import Optional

import httpx
from dotenv import load_dotenv

# Load env from backend/.env
_BACKEND_ENV = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(dotenv_path=_BACKEND_ENV, override=True)
load_dotenv(override=False)

logger = logging.getLogger("sarvam")

# ── Configuration ────────────────────────────────────────────────────────────

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
SARVAM_BASE_URL = os.getenv("SARVAM_BASE_URL", "https://api.sarvam.ai")
SARVAM_TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "bulbul:v3")
SARVAM_STT_MODEL = os.getenv("SARVAM_STT_MODEL", "saaras:v3")
SARVAM_TRANSLATE_MODEL = os.getenv("SARVAM_TRANSLATE_MODEL", "mayura:v1")

# Request timeout in seconds
_TIMEOUT = 30.0


def _get_api_key() -> str:
    """Return the Sarvam API key, re-reading from env if initially empty."""
    global SARVAM_API_KEY
    if not SARVAM_API_KEY:
        SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
    return SARVAM_API_KEY


def is_available() -> bool:
    """Check if Sarvam AI is configured (API key present)."""
    return bool(_get_api_key())


def _headers() -> dict:
    """Standard headers for Sarvam API requests."""
    return {
        "api-subscription-key": _get_api_key(),
    }


# ── Language code mapping ────────────────────────────────────────────────────
# App uses 2-letter codes; Sarvam uses BCP-47 (e.g. "hi-IN")

_LANG_TO_BCP47 = {
    "en": "en-IN",
    "hi": "hi-IN",
    "bn": "bn-IN",
    "ta": "ta-IN",
    "te": "te-IN",
    "mr": "mr-IN",
    "gu": "gu-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "pa": "pa-IN",
    "as": "as-IN",
    "or": "od-IN",   # Sarvam uses "od-IN" for Odia
    "ur": "ur-IN",
}

# Languages supported by Bulbul TTS (v3) — 11 languages
_TTS_SUPPORTED = {
    "en-IN", "hi-IN", "bn-IN", "ta-IN", "te-IN",
    "mr-IN", "gu-IN", "kn-IN", "ml-IN", "pa-IN", "od-IN",
}

# Languages supported by Sarvam Translate (mayura:v1) — 11 languages
_TRANSLATE_SUPPORTED = {
    "en-IN", "hi-IN", "bn-IN", "ta-IN", "te-IN",
    "mr-IN", "gu-IN", "kn-IN", "ml-IN", "pa-IN", "od-IN",
}


def to_bcp47(lang_code: str) -> str:
    """Convert 2-letter app language code to Sarvam BCP-47 format."""
    return _LANG_TO_BCP47.get(lang_code, "en-IN")


def tts_supports_language(lang_code: str) -> bool:
    """Check if Sarvam TTS supports the given language."""
    return to_bcp47(lang_code) in _TTS_SUPPORTED


def translate_supports_language(lang_code: str) -> bool:
    """Check if Sarvam Translate supports the given language."""
    return to_bcp47(lang_code) in _TRANSLATE_SUPPORTED


# ── Retry helper ─────────────────────────────────────────────────────────────

def _with_retry(fn, max_retries: int = 3, base_delay: float = 1.0):
    """Retry on transient HTTP errors (429, 5xx, timeouts)."""
    last_exc: Exception = Exception("Unknown error")
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            err_str = str(exc).lower()
            retryable = any(k in err_str for k in (
                "429", "500", "502", "503", "timeout", "timed out", "connection",
            ))
            if retryable and attempt < max_retries - 1:
                time.sleep(base_delay * (2 ** attempt))
                continue
            raise
    raise last_exc


# ── TTS — Sarvam Bulbul v3 ──────────────────────────────────────────────────

def text_to_speech(
    text: str,
    lang: str = "en",
    speaker: str = "meera",
    pace: float = 1.0,
) -> dict:
    """
    Convert text to speech using Sarvam Bulbul v3.

    Returns:
        {
            "success": bool,
            "audio_base64": str,     # base64-encoded audio
            "format": "wav",
            "engine": "sarvam-bulbul-v3",
            "error": str | None,
        }
    """
    if not is_available():
        return {
            "success": False,
            "audio_base64": "",
            "format": "",
            "engine": "sarvam-bulbul-v3",
            "error": "Sarvam API key not configured",
        }

    bcp47 = to_bcp47(lang)
    if bcp47 not in _TTS_SUPPORTED:
        return {
            "success": False,
            "audio_base64": "",
            "format": "",
            "engine": "sarvam-bulbul-v3",
            "error": f"Language '{lang}' not supported by Sarvam TTS. Supported: {', '.join(sorted(k.split('-')[0] for k in _TTS_SUPPORTED))}",
        }

    # Sarvam Bulbul v3 max: 2500 characters
    safe_text = text[:2500] if text else ""
    if not safe_text.strip():
        return {
            "success": False,
            "audio_base64": "",
            "format": "",
            "engine": "sarvam-bulbul-v3",
            "error": "Empty text provided",
        }

    payload = {
        "text": safe_text,
        "target_language_code": bcp47,
        "model": SARVAM_TTS_MODEL,
        "speaker": speaker,
        "pace": pace,
        "speech_sample_rate": "22050",
        "output_audio_codec": "mp3",
    }

    try:
        def _call():
            with httpx.Client(timeout=_TIMEOUT) as client:
                resp = client.post(
                    f"{SARVAM_BASE_URL}/text-to-speech",
                    headers={**_headers(), "Content-Type": "application/json"},
                    json=payload,
                )
                resp.raise_for_status()
                return resp.json()

        data = _with_retry(_call)
        audios = data.get("audios", [])
        if not audios:
            return {
                "success": False,
                "audio_base64": "",
                "format": "",
                "engine": "sarvam-bulbul-v3",
                "error": "Sarvam returned empty audio response",
            }

        # Sarvam returns base64-encoded audio in the "audios" array
        audio_b64 = audios[0]

        logger.info("Sarvam TTS success: lang=%s, chars=%d", lang, len(safe_text))
        return {
            "success": True,
            "audio_base64": audio_b64,
            "format": "mp3",
            "engine": "sarvam-bulbul-v3",
            "error": None,
        }

    except Exception as exc:
        logger.error("Sarvam TTS failed: %s", str(exc))
        return {
            "success": False,
            "audio_base64": "",
            "format": "",
            "engine": "sarvam-bulbul-v3",
            "error": f"Sarvam TTS error: {str(exc)}",
        }


# ── STT — Sarvam Saaras v3 ──────────────────────────────────────────────────

def speech_to_text(
    audio_content: bytes,
    language: str = "unknown",
    filename: str = "audio.wav",
) -> dict:
    """
    Transcribe audio using Sarvam Saaras v3.

    Args:
        audio_content: Raw audio file bytes
        language: 2-letter language code or "unknown" for auto-detect
        filename: Original filename (for MIME type hint)

    Returns:
        {
            "success": bool,
            "text": str,
            "detected_language": str,   # BCP-47 code from Sarvam
            "engine": "sarvam-saaras-v3",
            "error": str | None,
        }
    """
    if not is_available():
        return {
            "success": False,
            "text": "",
            "detected_language": "unknown",
            "engine": "sarvam-saaras-v3",
            "error": "Sarvam API key not configured",
        }

    # Map language to BCP-47 for Sarvam; "unknown" triggers auto-detect
    lang_code = "unknown"
    if language and language != "unknown":
        lang_code = to_bcp47(language)

    # Determine MIME type from filename extension
    ext = os.path.splitext(filename)[1].lower()
    mime_map = {
        ".wav": "audio/wav",
        ".mp3": "audio/mpeg",
        ".webm": "audio/webm",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
        ".aac": "audio/aac",
        ".m4a": "audio/mp4",
        ".amr": "audio/amr",
    }
    content_type = mime_map.get(ext, "audio/wav")

    try:
        def _call():
            with httpx.Client(timeout=_TIMEOUT) as client:
                resp = client.post(
                    f"{SARVAM_BASE_URL}/speech-to-text",
                    headers=_headers(),
                    files={"file": (filename, audio_content, content_type)},
                    data={
                        "model": SARVAM_STT_MODEL,
                        "language_code": lang_code,
                    },
                )
                resp.raise_for_status()
                return resp.json()

        data = _with_retry(_call)
        transcript = data.get("transcript", "")
        detected = data.get("language_code", lang_code)

        logger.info("Sarvam STT success: detected_lang=%s, chars=%d", detected, len(transcript))
        return {
            "success": True,
            "text": transcript,
            "detected_language": detected,
            "engine": "sarvam-saaras-v3",
            "error": None,
        }

    except Exception as exc:
        logger.error("Sarvam STT failed: %s", str(exc))
        return {
            "success": False,
            "text": "",
            "detected_language": "unknown",
            "engine": "sarvam-saaras-v3",
            "error": f"Sarvam STT error: {str(exc)}",
        }


# ── Translation — Sarvam Mayura v1 ──────────────────────────────────────────

# Quality mode mapping: app modes → Sarvam modes
_MODE_MAP = {
    "literal": "formal",
    "natural": "modern-colloquial",
    "formal": "formal",
}


def translate(
    text: str,
    source_lang: str,
    target_lang: str,
    quality_mode: str = "natural",
) -> dict:
    """
    Translate text using Sarvam Mayura v1.

    Args:
        text: Text to translate (max 1000 chars for mayura:v1)
        source_lang: 2-letter source language code
        target_lang: 2-letter target language code
        quality_mode: "literal", "natural", or "formal"

    Returns:
        {
            "success": bool,
            "translated_text": str,
            "source_lang": str,
            "target_lang": str,
            "quality_mode": str,
            "engine": "sarvam-mayura-v1",
            "error": str | None,
        }
    """
    if not is_available():
        return {
            "success": False,
            "translated_text": text,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "quality_mode": quality_mode,
            "engine": "sarvam-mayura-v1",
            "error": "Sarvam API key not configured",
        }

    src_bcp47 = to_bcp47(source_lang)
    tgt_bcp47 = to_bcp47(target_lang)

    # Check language support
    if src_bcp47 not in _TRANSLATE_SUPPORTED and source_lang != "auto":
        return {
            "success": False,
            "translated_text": text,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "quality_mode": quality_mode,
            "engine": "sarvam-mayura-v1",
            "error": f"Source language '{source_lang}' not supported by Sarvam Translate",
        }

    if tgt_bcp47 not in _TRANSLATE_SUPPORTED:
        return {
            "success": False,
            "translated_text": text,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "quality_mode": quality_mode,
            "engine": "sarvam-mayura-v1",
            "error": f"Target language '{target_lang}' not supported by Sarvam Translate",
        }

    # Mayura v1 max input: 1000 characters
    safe_text = text[:1000] if text else ""
    if not safe_text.strip():
        return {
            "success": False,
            "translated_text": "",
            "source_lang": source_lang,
            "target_lang": target_lang,
            "quality_mode": quality_mode,
            "engine": "sarvam-mayura-v1",
            "error": "Empty text provided",
        }

    sarvam_mode = _MODE_MAP.get(quality_mode, "modern-colloquial")

    payload = {
        "input": safe_text,
        "source_language_code": src_bcp47,
        "target_language_code": tgt_bcp47,
        "model": SARVAM_TRANSLATE_MODEL,
        "mode": sarvam_mode,
    }

    try:
        def _call():
            with httpx.Client(timeout=_TIMEOUT) as client:
                resp = client.post(
                    f"{SARVAM_BASE_URL}/translate",
                    headers={**_headers(), "Content-Type": "application/json"},
                    json=payload,
                )
                resp.raise_for_status()
                return resp.json()

        data = _with_retry(_call)
        translated = data.get("translated_text", "")

        if not translated:
            return {
                "success": False,
                "translated_text": text,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "quality_mode": quality_mode,
                "engine": "sarvam-mayura-v1",
                "error": "Sarvam returned empty translation",
            }

        logger.info(
            "Sarvam Translate success: %s→%s, chars=%d",
            source_lang, target_lang, len(translated),
        )
        return {
            "success": True,
            "translated_text": translated,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "quality_mode": quality_mode,
            "engine": "sarvam-mayura-v1",
            "error": None,
        }

    except Exception as exc:
        logger.error("Sarvam Translate failed: %s", str(exc))
        return {
            "success": False,
            "translated_text": text,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "quality_mode": quality_mode,
            "engine": "sarvam-mayura-v1",
            "error": f"Sarvam Translate error: {str(exc)}",
        }
