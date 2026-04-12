from fastapi import APIRouter, HTTPException
from models import TranslationRequest, TranslationResponse, BatchTranslationRequest
from utils.ai import translate_text, ai_complete, _sanitize_external
from utils.audit import log_action

router = APIRouter(prefix="/api/translation", tags=["Translation"])


@router.post("/", response_model=TranslationResponse)
def translate(req: TranslationRequest):
    result = translate_text(req.text, req.source_lang, req.target_lang, req.quality_mode or "natural")
    try:
        log_action(
            "translate",
            "translation",
            details=f"{req.source_lang} -> {req.target_lang} ({req.quality_mode or 'natural'})"
        )
    except Exception:
        pass
    return TranslationResponse(**result)


@router.post("/batch")
def batch_translate(req: BatchTranslationRequest):
    import json as _json
    if not req.entries:
        return {"translations": {}}

    results = {}
    # Process in chunks of 50
    for i in range(0, len(req.entries), 50):
        chunk = req.entries[i:i+50]
        lines = "\n".join(f"{e.key}||{_sanitize_external(e.text, max_chars=500)}" for e in chunk)
        prompt = (
            f"Translate each line from {req.source_lang or 'English'} to {req.target_lang}. "
            f"Quality mode: {req.quality_mode or 'natural'}. "
            "Input format: key||text. Return a JSON object mapping each key to its translated text. "
            "Only return valid JSON, no markdown fences.\n\n" + lines
        )
        raw = ai_complete(prompt, system="You are a professional translator. Return only valid JSON.", temperature=0.1)
        if raw:
            try:
                import re
                cleaned = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.MULTILINE)
                cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE).strip()
                parsed = _json.loads(cleaned)
                results.update(parsed)
            except Exception:
                pass
        # Backfill missing keys with original text
        for e in chunk:
            if e.key not in results:
                results[e.key] = e.text

    log_action("batch_translate", "translation", details=f"entries={len(req.entries)}, target={req.target_lang}")
    return {"translations": results}


@router.get("/languages")
def supported_languages():
    return {
        "languages": [
            {"code": "en", "name": "English"},
            {"code": "hi", "name": "Hindi (हिंदी)"},
            {"code": "bn", "name": "Bengali (বাংলা)"},
            {"code": "ta", "name": "Tamil (தமிழ்)"},
            {"code": "te", "name": "Telugu (తెలుగు)"},
            {"code": "mr", "name": "Marathi (मराठी)"},
            {"code": "gu", "name": "Gujarati (ગુજરાતી)"},
            {"code": "kn", "name": "Kannada (ಕನ್ನಡ)"},
            {"code": "ml", "name": "Malayalam (മലയാളം)"},
            {"code": "pa", "name": "Punjabi (ਪੰਜਾਬੀ)"},
            {"code": "as", "name": "Assamese (অসমীয়া)"},
            {"code": "or", "name": "Odia (ଓଡ଼ିଆ)"},
        ]
    }
