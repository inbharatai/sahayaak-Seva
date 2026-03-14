from fastapi import APIRouter
from models import TranslationRequest, TranslationResponse
from utils.ai import translate_text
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


@router.get("/languages")
def supported_languages():
    return {
        "languages": [
            {"code": "en", "name": "English"},
            {"code": "hi", "name": "Hindi"},
            {"code": "ta", "name": "Tamil"},
            {"code": "te", "name": "Telugu"},
            {"code": "kn", "name": "Kannada"},
            {"code": "ml", "name": "Malayalam"},
            {"code": "mr", "name": "Marathi"},
            {"code": "gu", "name": "Gujarati"},
            {"code": "bn", "name": "Bengali"},
            {"code": "pa", "name": "Punjabi"},
            {"code": "or", "name": "Odia"},
            {"code": "as", "name": "Assamese"},
            {"code": "ur", "name": "Urdu"},
        ]
    }
