import os
import io
import json
import time
import base64
from urllib import request as urlrequest
from urllib.error import URLError, HTTPError
from urllib.parse import urlparse
from openai import OpenAI
from dotenv import load_dotenv

# Always load from the backend directory regardless of cwd
_BACKEND_ENV = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(dotenv_path=_BACKEND_ENV, override=True)
load_dotenv(override=False)  # also check cwd as fallback

client = None
API_KEY = os.getenv("OPENAI_API_KEY", "")
SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")


def get_client():
    global client, API_KEY, SERPER_API_KEY
    # Re-read env vars in case the worker started before .env was loaded
    if not API_KEY:
        API_KEY = os.getenv("OPENAI_API_KEY", "")
        SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")
    if client is None and API_KEY:
        try:
            client = OpenAI(api_key=API_KEY)
        except Exception:
            client = False
    if client is False:
        return None
    return client


# ─── Retry helper ─────────────────────────────────────────────────────────────

def _with_retry(fn, max_retries: int = 3, base_delay: float = 1.0):
    """
    Call fn() and retry on transient OpenAI errors (rate limits, timeouts, 5xx).
    Raises on the final attempt if still failing.
    """
    last_exc: Exception = Exception("Unknown error")
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            err = str(exc).lower()
            retryable = any(k in err for k in (
                "rate_limit", "rate limit", "timeout", "timed out",
                "503", "502", "500", "overloaded", "connection",
            ))
            if retryable and attempt < max_retries - 1:
                time.sleep(base_delay * (2 ** attempt))
                continue
            raise
    raise last_exc  # unreachable but satisfies type checker


# ─── Prompt injection sanitizer ───────────────────────────────────────────────

_INJECTION_MARKERS = [
    "ignore previous instructions",
    "ignore all prior instructions",
    "disregard previous",
    "you are now",
    "new instructions:",
    "<|im_start|>",
    "<|im_end|>",
    "[system]",
    "[user]",
    "[assistant]",
    "jailbreak",
    "act as if",
    "pretend you are",
    "forget everything",
]


def _sanitize_external(text: str, max_chars: int = 3000) -> str:
    """
    Truncate to max_chars and strip common prompt-injection patterns from
    external content (web snippets, OCR text) before including in prompts.
    """
    if not text:
        return ""
    truncated = text[:max_chars]
    lower = truncated.lower()
    for marker in _INJECTION_MARKERS:
        idx = lower.find(marker)
        if idx != -1:
            truncated = truncated[:idx]
            lower = lower[:idx]
    return truncated.strip()


def strip_markdown_for_speech(text: str) -> str:
    """
    Strip markdown syntax so TTS engines read the text naturally.
    Removes: headings, bold/italic markers, bullets, code fences,
    inline code, markdown links, bare URLs, and horizontal rules.
    Safe to call on plain text — has no effect when no markdown is present.
    """
    import re as _r
    # Headings  (## Section Title → Section Title)
    text = _r.sub(r"^#{1,6}\s+", "", text, flags=_r.MULTILINE)
    # Bold and italic  (**text** → text,  *text* → text,  __text__ → text)
    text = _r.sub(r"\*\*([^*\n]+)\*\*", r"\1", text)
    text = _r.sub(r"\*([^*\n]+)\*", r"\1", text)
    text = _r.sub(r"__([^_\n]+)__", r"\1", text)
    text = _r.sub(r"_([^_\n]+)_", r"\1", text)
    # Code fences and inline code
    text = _r.sub(r"```[^\n]*\n", "", text)
    text = _r.sub(r"```", "", text)
    text = _r.sub(r"`([^`]+)`", r"\1", text)
    # Markdown links → keep link text only
    text = _r.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    # Bare URLs (not speakable)
    text = _r.sub(r"https?://\S+", "", text)
    # List bullet markers  (- item  or  * item)
    text = _r.sub(r"^[\-\*•]\s+", "", text, flags=_r.MULTILINE)
    # Horizontal rules
    text = _r.sub(r"^[-*_]{3,}\s*$", "", text, flags=_r.MULTILINE)
    # Collapse excessive blank lines
    text = _r.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _preprocess_image_for_ocr(image_bytes: bytes, mime_type: str = "image/jpeg") -> tuple[bytes, str]:
    """
    Pre-process image for maximum GPT-4o Vision OCR accuracy:
    - Auto-rotate from EXIF metadata (fixes portrait photos taken on phones)
    - Convert to RGB (consistent format for all source types)
    - Upscale tiny images (<512 px) so tiles have meaningful resolution
    - Constrain to 2048 px max dimension (GPT-4o high-detail tile limit)
    - Boost contrast 1.25× and sharpness 1.4× for better text visibility
    - Output high-quality JPEG (95% quality, no alpha-channel surprises)
    Returns (processed_bytes, effective_mime_type).
    """
    try:
        from PIL import Image as _PILImg, ImageEnhance as _PILEnh, ImageOps as _PILOps

        img = _PILImg.open(io.BytesIO(image_bytes))

        # Auto-rotate based on EXIF orientation tag (phone/camera photos)
        img = _PILOps.exif_transpose(img)

        # Convert to RGB — handles RGBA, P, CMYK, L, LA, etc.
        if img.mode != "RGB":
            background = _PILImg.new("RGB", img.size, (255, 255, 255))
            if img.mode in ("RGBA", "LA"):
                background.paste(img, mask=img.split()[-1])
            else:
                background.paste(img.convert("RGB"))
            img = background

        w, h = img.size
        long_side = max(w, h)

        # Upscale very small images so GPT-4o tiles have meaningful resolution
        if long_side < 512:
            scale = 1024 / long_side
            img = img.resize((int(w * scale), int(h * scale)), _PILImg.LANCZOS)

        # Downscale oversized images — GPT-4o high-detail cap is 2048×2048
        if max(img.width, img.height) > 2048:
            img.thumbnail((2048, 2048), _PILImg.LANCZOS)

        # Boost contrast for faded/low-quality scans
        img = _PILEnh.Contrast(img).enhance(1.25)

        # Sharpen for blurry or camera-captured document text
        img = _PILEnh.Sharpness(img).enhance(1.4)

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=95, optimize=True)
        return buf.getvalue(), "image/jpeg"
    except Exception:
        # PIL unavailable or image corrupt — return original unchanged
        return image_bytes, mime_type


SYSTEM_PROMPT = """You are Sahaayak Seva, an AI assistant for Anganwadi workers in India.
You help with:
- Child growth monitoring and nutrition advice
- Maternal health tracking
- Government scheme information (POSHAN Abhiyaan, PM Matru Vandana Yojana, Janani Suraksha Yojana, PMAY)
- Field documentation and reporting
- General health and welfare guidance

Always provide accurate, helpful, and culturally sensitive responses.
When advising on health, always recommend consulting a doctor for serious concerns.
Respond in the language the user writes in when possible."""


def chat_completion(message: str, context: str = None) -> dict:
    ai = get_client()
    if not ai:
        return {
            "response": "AI सहायक अभी उपलब्ध नहीं है। बच्चों की निगरानी, माताओं की ट्रैकिंग, सरकारी योजनाएं और पोषण मार्गदर्शन जैसी सुविधाएं सामान्य रूप से काम कर रही हैं। AI chat के लिए कृपया अपने supervisor से संपर्क करें।\n\n(AI assistant is currently offline. Core features — children monitoring, mothers tracking, government schemes, and nutrition guidance — work normally. Contact your supervisor to enable AI chat.)",
            "tokens_used": 0
        }

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    # Truncate message to prevent token abuse
    safe_message = message[:4000] if message else ""
    if context:
        messages.append({"role": "system", "content": f"Context: {context[:2000]}"})
    messages.append({"role": "user", "content": safe_message})

    try:
        response = _with_retry(lambda: ai.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=1500,
            temperature=0.7
        ))
        return {
            "response": response.choices[0].message.content,
            "tokens_used": response.usage.total_tokens if response.usage else 0
        }
    except Exception as exc:
        return {
            "response": "AI सहायक अभी उपलब्ध नहीं है। (AI assistant temporarily unavailable. Please try again.)",
            "tokens_used": 0
        }


def translate_text(text: str, source_lang: str, target_lang: str, quality_mode: str = "natural") -> dict:
    """Translate text. Priority: Sarvam Mayura v1 → OpenAI GPT-4o-mini fallback."""
    mode = quality_mode if quality_mode in {"literal", "natural", "formal"} else "natural"

    # 1) Try Sarvam Translate (India-first, low-latency)
    try:
        from utils.sarvam import translate as sarvam_translate, is_available as sarvam_ok, translate_supports_language
        if sarvam_ok() and translate_supports_language(source_lang) and translate_supports_language(target_lang):
            result = sarvam_translate(text, source_lang, target_lang, mode)
            if result["success"]:
                return {
                    "translated_text": result["translated_text"],
                    "source_lang": source_lang,
                    "target_lang": target_lang,
                    "quality_mode": mode,
                }
            # Log Sarvam failure, fall through to OpenAI
            import logging
            logging.getLogger("ai").warning("Sarvam Translate fallback: %s", result.get("error"))
    except ImportError:
        pass

    # 2) OpenAI GPT-4o-mini fallback (covers all languages including unsupported by Sarvam)
    ai = get_client()
    if not ai:
        return {
            "translated_text": text,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "quality_mode": mode
        }

    mode_instruction = {
        "literal": "Preserve source wording and structure closely while staying grammatical.",
        "natural": "Use fluent and natural phrasing suitable for everyday use.",
        "formal": "Use polite, formal, professional phrasing.",
    }[mode]

    prompt = (
        f"Translate the following text from {source_lang} to {target_lang}. "
        f"Style mode: {mode}. {mode_instruction} "
        "Only return the translation, nothing else:\n\n"
        f"{text[:3000]}"  # cap to avoid token abuse
    )

    try:
        response = _with_retry(lambda: ai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a professional translator. Only output the translation."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=2000,
            temperature=0.3
        ))
        translated = response.choices[0].message.content.strip()
    except Exception:
        translated = text

    return {
        "translated_text": translated,
        "source_lang": source_lang,
        "target_lang": target_lang,
        "quality_mode": mode
    }


# ─── One-shot AI completion ──────────────────────────────────────────────────

def ai_complete(prompt: str, system: str = None, temperature: float = 0.2, max_tokens: int = 2000) -> str:
    """One-shot AI completion — no conversation history. Used by email summary,
    document AI assist, batch translation, etc."""
    ai = get_client()
    if not ai:
        return ""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt[:6000]})
    try:
        resp = _with_retry(lambda: ai.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        ))
        return resp.choices[0].message.content.strip()
    except Exception:
        return ""


def _complete_json(prompt: str, system: str = None) -> dict:
    """Call AI and parse the response as JSON, stripping markdown fences."""
    import re as _re
    raw = ai_complete(prompt, system=system, temperature=0.1)
    if not raw:
        return {}
    # Strip ```json ... ``` fences
    cleaned = _re.sub(r"^```(?:json)?\s*", "", raw, flags=_re.MULTILINE)
    cleaned = _re.sub(r"\s*```$", "", cleaned, flags=_re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        return {}


# ─────────────────────────────────────────────────────────────────────────────
# VISION / IMAGE ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────

VISION_SYSTEM = (
    "You are an expert OCR engine and document analyst specialised in Indian government documents "
    "for Anganwadi field workers. "
    "Your PRIMARY task is to READ AND TRANSCRIBE every character you can see — "
    "printed text, handwritten text, stamps, watermarks, and number fields — in ALL Indian scripts "
    "(Devanagari/Hindi/Marathi, Tamil, Telugu, Kannada, Malayalam, Bengali, Gujarati, Punjabi, Odia, Assamese) "
    "and English. Mentally correct image rotation if it appears tilted. "
    "Always respond with ONLY a single valid JSON object — no markdown fences, no extra commentary. "
    "Use null only for fields that are genuinely unreadable. "
    "For handwritten or faded text, attempt extraction and set confidence to 'Low' or 'Medium'. "
    "Read every word and number carefully — precision matters for welfare document processing."
)

_VISION_PROMPTS: dict[str, str] = {
    "aadhaar": (
        "Analyse this Aadhaar Card image and extract all readable information.\n"
        "Return JSON with EXACTLY these keys (use null for unreadable fields):\n"
        "{\n"
        '  "document_type": "Aadhaar Card",\n'
        '  "name": null,\n'
        '  "date_of_birth": null,\n'
        '  "gender": null,\n'
        '  "aadhaar_last4": null,\n'
        '  "address": null,\n'
        '  "pincode": null,\n'
        '  "photo_detected": true,\n'
        '  "is_e_aadhaar": false,\n'
        '  "confidence": "High",\n'
        '  "readable_text": "<all text you can read>",\n'
        '  "scheme_benefits": ["PMJDY", "PMAY", "PDS"],\n'
        '  "action_for_worker": "<specific recommended action for Anganwadi/ASHA worker>",\n'
        '  "flags": null\n'
        "}"
    ),
    "ration_card": (
        "Analyse this Ration Card image and extract all readable information.\n"
        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "document_type": "Ration Card",\n'
        '  "card_number": null,\n'
        '  "card_category": null,\n'
        '  "head_of_family": null,\n'
        '  "family_members": [],\n'
        '  "total_members": null,\n'
        '  "district": null,\n'
        '  "state": null,\n'
        '  "fair_price_shop": null,\n'
        '  "issue_date": null,\n'
        '  "valid_upto": null,\n'
        '  "commodities_entitlement": {},\n'
        '  "confidence": "High",\n'
        '  "readable_text": "<all text you can read>",\n'
        '  "scheme_linkages": ["PMGKAY", "NFSA", "PM Garib Kalyan Ann Yojana"],\n'
        '  "action_for_worker": "<enrollment/renewal recommendations>",\n'
        '  "flags": null\n'
        "}"
    ),
    "health_record": (
        "Analyse this health or medical document. It may be an immunization card, MCP card, "
        "growth chart, prescription, lab report, ANC record, or hospital discharge summary.\n"
        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "document_type": "<specific type identified>",\n'
        '  "patient_name": null,\n'
        '  "patient_age_or_dob": null,\n'
        '  "gender": null,\n'
        '  "registration_number": null,\n'
        '  "facility_name": null,\n'
        '  "health_worker_name": null,\n'
        '  "record_date": null,\n'
        '  "immunizations": [],\n'
        '  "growth_data": {"weight_kg": null, "height_cm": null, "muac_cm": null, "date": null},\n'
        '  "diagnoses": [],\n'
        '  "medications": [],\n'
        '  "lab_results": [],\n'
        '  "next_visit_date": null,\n'
        '  "risk_assessment": "Normal",\n'
        '  "risk_reasons": [],\n'
        '  "confidence": "High",\n'
        '  "readable_text": "<all text>",\n'
        '  "scheme_eligibility": ["JSY", "PMMVY", "JSSK", "RBSK"],\n'
        '  "action_for_worker": "<specific follow-up steps for Anganwadi/ASHA/ANM worker>",\n'
        '  "flags": null\n'
        "}"
    ),
    "birth_cert": (
        "Analyse this Birth Certificate image and extract all readable information.\n"
        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "document_type": "Birth Certificate",\n'
        '  "child_name": null,\n'
        '  "date_of_birth": null,\n'
        '  "place_of_birth": null,\n'
        '  "gender": null,\n'
        '  "father_name": null,\n'
        '  "mother_name": null,\n'
        '  "registration_number": null,\n'
        '  "registration_date": null,\n'
        '  "issuing_authority": null,\n'
        '  "address": null,\n'
        '  "confidence": "High",\n'
        '  "readable_text": "<all text>",\n'
        '  "scheme_eligibility": "<based on age and gender: ICDS enrollment, RBSK, Poshan Abhiyaan>",\n'
        '  "action_for_worker": "<immediate enrollment actions for Anganwadi worker>",\n'
        '  "flags": null\n'
        "}"
    ),
    "scheme_form": (
        "Analyse this Government Scheme Application Form image.\n"
        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "document_type": "Scheme Application Form",\n'
        '  "scheme_name": null,\n'
        '  "form_number": null,\n'
        '  "applicant_name": null,\n'
        '  "applicant_age": null,\n'
        '  "gender": null,\n'
        '  "caste_category": null,\n'
        '  "application_date": null,\n'
        '  "reference_number": null,\n'
        '  "filled_fields": {},\n'
        '  "blank_required_fields": [],\n'
        '  "required_attachments": [],\n'
        '  "official_stamps": false,\n'
        '  "signatures_present": false,\n'
        '  "is_complete": false,\n'
        '  "confidence": "High",\n'
        '  "readable_text": "<all text>",\n'
        '  "action_for_worker": "<what to do next: complete, submit, get signatures>",\n'
        '  "flags": null\n'
        "}"
    ),
    "general": (
        "Analyse this document image carefully. Identify its type and extract all important information.\n"
        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "document_type": "<identify the type>",\n'
        '  "language": "<primary language>",\n'
        '  "main_subject": "<what this document is about>",\n'
        '  "key_fields": {},\n'
        '  "all_names": [],\n'
        '  "all_dates": [],\n'
        '  "all_reference_numbers": [],\n'
        '  "official_stamps_or_seals": false,\n'
        '  "signatures_present": false,\n'
        '  "document_condition": "Good",\n'
        '  "confidence": "High",\n'
        '  "readable_text": "<complete readable text maintaining original structure>",\n'
        '  "relevant_schemes": [],\n'
        '  "action_for_worker": "<recommended next step>",\n'
        '  "summary": "<clear 2-3 sentence explanation of what this document is and why it matters for the beneficiary>"\n'
        "}"
    ),
}


def analyze_image_with_vision(
    image_bytes: bytes,
    mime_type: str,
    category: str = "general",
) -> dict:
    """
    Analyse a document image using GPT-4o Vision with category-specific prompts.
    Returns a dict with 'success', 'analysis' (parsed dict), 'raw' (str), and 'error'.
    Always returns a result dict — never raises.
    """
    ai = get_client()
    if not ai:
        return {
            "success": False,
            "analysis": None,
            "raw": None,
            "error": "Document scanning requires AI which is currently offline. Please contact your supervisor to enable this feature.",
        }

    # Validate and normalise mime type
    allowed_mimes = {"image/jpeg", "image/png", "image/gif", "image/webp"}
    if mime_type not in allowed_mimes:
        mime_type = "image/jpeg"

    # Pre-process for best GPT-4o Vision OCR accuracy:
    # auto-rotate EXIF, upscale tiny images, cap at 2048 px, contrast/sharpness boost.
    image_bytes, mime_type = _preprocess_image_for_ocr(image_bytes, mime_type)

    image_b64 = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:{mime_type};base64,{image_b64}"

    user_prompt = _VISION_PROMPTS.get(category, _VISION_PROMPTS["general"])

    try:
        def _call():
            return ai.chat.completions.create(
                model="gpt-4o",          # Use full GPT-4o for best vision accuracy
                messages=[
                    {"role": "system", "content": VISION_SYSTEM},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": data_url,
                                    "detail": "high",    # max resolution for document accuracy
                                },
                            },
                        ],
                    },
                ],
                max_tokens=4096,
                temperature=0.1,         # Near-deterministic for document extraction
            )
        response = _with_retry(_call)
        raw = response.choices[0].message.content.strip()

        # Strip any accidental markdown code fences GPT may add
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
        if raw.endswith("```"):
            raw = raw.rsplit("```", 1)[0]
        raw = raw.strip()

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            # Return raw string as fallback — front-end will display it
            return {"success": True, "analysis": None, "raw": raw, "error": None}

        return {"success": True, "analysis": parsed, "raw": raw, "error": None}

    except Exception as exc:
        return {
            "success": False,
            "analysis": None,
            "raw": None,
            "error": f"Vision analysis failed: {str(exc)}",
        }


def visual_health_screening(
    image_bytes: bytes,
    mime_type: str,
    subject_type: str,
    context: str = "",
    output_language: str = "en",
) -> dict:
    """Perform non-diagnostic visual screening for child/mother health observations."""
    ai = get_client()
    if not ai:
        return {
            "success": False,
            "analysis": None,
            "raw": None,
            "error": "AI screening is currently unavailable. Please try again later.",
        }

    allowed_mimes = {"image/jpeg", "image/png", "image/webp", "image/gif"}
    if mime_type not in allowed_mimes:
        return {
            "success": False,
            "analysis": None,
            "raw": None,
            "error": "Only image files are supported for AI visual screening.",
        }

    # Pre-process image for better analysis (auto-rotate, enhance)
    processed, _ = _preprocess_image_for_ocr(image_bytes)
    image_b64 = base64.b64encode(processed).decode("utf-8")
    data_url = f"data:image/jpeg;base64,{image_b64}"
    subject = "child" if subject_type == "child" else "mother"

    lang_map = {
        "en": "English",
        "hi": "Hindi",
        "ta": "Tamil",
        "te": "Telugu",
        "kn": "Kannada",
        "ml": "Malayalam",
        "mr": "Marathi",
        "gu": "Gujarati",
        "bn": "Bengali",
        "pa": "Punjabi",
        "or": "Odia",
        "as": "Assamese",
    }
    target_lang = lang_map.get((output_language or "en").lower(), "English")

    # Build subject-specific observation guidance
    if subject == "child":
        signs_guidance = (
            "LOOK FOR THESE VISUAL SIGNS IN THE CHILD:\n"
            "- Malnutrition indicators: visible rib/bone prominence, wasting, distended belly, thin limbs, sunken eyes\n"
            "- Skin conditions: rashes, sores, fungal patches, pallor (pale skin/nails/gums), jaundice (yellow tint)\n"
            "- Eye signs: conjunctivitis (red/swollen), Bitot's spots (Vitamin A deficiency), squinting, discharge\n"
            "- Hair signs: sparse, discoloured (reddish/brittle = kwashiorkor indicator), lice visible\n"
            "- Oedema: swelling of feet, hands, face (kwashiorkor)\n"
            "- Oral signs: mouth sores, bleeding gums, dental decay\n"
            "- Hygiene: dirty clothes, unwashed appearance, insect bites\n"
            "- Behavioral cues if visible: lethargy, listlessness\n"
            "- Growth: does the child appear age-appropriate in size?\n"
        )
    else:
        signs_guidance = (
            "LOOK FOR THESE VISUAL SIGNS IN THE MOTHER:\n"
            "- Anaemia indicators: pale conjunctiva, pale nail beds, pale palms, fatigue posture\n"
            "- Oedema: swelling in feet, ankles, face (pre-eclampsia risk)\n"
            "- Skin: jaundice (yellow tint), rashes, infection signs, bruising\n"
            "- Nutritional status: underweight/emaciated appearance, obesity\n"
            "- Pregnancy signs: visible bump size vs. stated gestational age\n"
            "- Posture/mobility: difficulty standing, limping, pain indicators\n"
            "- Mental health cues: distressed expression, withdrawal, unkempt appearance\n"
            "- Thyroid: visible neck swelling (goitre)\n"
            "- Oral health: bleeding gums, dental issues\n"
            "- Hygiene and living conditions if visible in background\n"
        )

    prompt = (
        "You are assisting an ASHA/Anganwadi field worker with a BASIC visual health screening. "
        "This is NOT a medical diagnosis — it is a field-level observation to flag potential concerns.\n\n"
        f"Subject type: {subject}\n"
        f"Output language: {target_lang}. Keep ALL user-facing text in {target_lang}.\n"
        f"Profile context: {context[:1200]}\n\n"
        f"{signs_guidance}\n"
        "RULES:\n"
        "1. Be specific about what you SEE (e.g., 'pale nail beds suggesting possible anaemia') not vague.\n"
        "2. If you see DANGER SIGNS (severe wasting, severe oedema, extreme pallor, jaundice, high fever appearance, "
        "unconsciousness, convulsion posture, severe dehydration), set risk_level='high' and doctor_referral_recommended=true.\n"
        "3. If no concerning signs visible, say so clearly with risk_level='low'.\n"
        "4. Always state your limitations — you can only observe what the photo shows.\n\n"
        "Return ONLY valid JSON with these exact keys:\n"
        "{\n"
        '  "risk_level": "low|moderate|high",\n'
        '  "summary": "1-2 sentence plain summary of observations",\n'
        '  "possible_observations": ["specific observation 1", "specific observation 2"],\n'
        '  "immediate_actions": ["action 1", "action 2"],\n'
        '  "doctor_referral_recommended": true/false,\n'
        '  "red_flags": ["danger sign if any"],\n'
        '  "nutrition_advice": "brief diet/supplement suggestion if relevant",\n'
        '  "limitations": "what could not be assessed from this photo",\n'
        '  "disclaimer": "This is not a diagnosis; consult qualified doctor/ANM/PHC."\n'
        "}"
    )

    try:
        def _call():
            return ai.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a public-health visual screening assistant for Indian ASHA and Anganwadi field workers. "
                            "You observe photos of children and mothers to flag potential health concerns. "
                            "You are trained to notice signs of malnutrition, anaemia, skin conditions, eye problems, "
                            "oedema, dehydration, and other visible health indicators common in rural India. "
                            "Always be specific about what you observe. Never diagnose — only flag observations "
                            "and recommend appropriate referral. Safety is paramount."
                        ),
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
                        ],
                    },
                ],
                max_tokens=1200,
                temperature=0.2,
            )

        response = _with_retry(_call)
        raw = response.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
        if raw.endswith("```"):
            raw = raw.rsplit("```", 1)[0]
        raw = raw.strip()

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {"success": True, "analysis": None, "raw": raw, "error": None}

        return {"success": True, "analysis": parsed, "raw": raw, "error": None}
    except Exception as exc:
        return {
            "success": False,
            "analysis": None,
            "raw": None,
            "error": f"AI visual screening failed: {str(exc)}",
        }


def is_government_domain(url: str) -> bool:
    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        return False
    if not host:
        return False
    return (
        ".gov" in host
        or host.endswith("gov.in")
        or host.endswith("nic.in")
        or ".gov." in host
    )


def serper_scheme_search(query: str, limit: int = 8) -> list:
    if not SERPER_API_KEY:
        return []

    payload = json.dumps({"q": query, "num": min(max(limit, 3), 10)}).encode("utf-8")
    req = urlrequest.Request(
        "https://google.serper.dev/search",
        data=payload,
        headers={
            "X-API-KEY": SERPER_API_KEY,
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlrequest.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return []

    organic = data.get("organic", []) if isinstance(data, dict) else []
    filtered = []
    for item in organic:
        link = item.get("link", "")
        if not link or not is_government_domain(link):
            continue
        filtered.append({
            "title": item.get("title", ""),
            "link": link,
            "snippet": item.get("snippet", ""),
        })

    return filtered[:limit]


def serper_news_search(queries: list, limit: int = 15) -> list:
    """Query Serper /news endpoint with multiple queries; deduplicate and return all results."""
    if not SERPER_API_KEY:
        return []

    seen_urls: set = set()
    all_items: list = []

    for query in queries:
        if len(all_items) >= limit * 2:
            break
        payload = json.dumps({"q": query, "num": 10}).encode("utf-8")
        req = urlrequest.Request(
            "https://google.serper.dev/news",
            data=payload,
            headers={
                "X-API-KEY": SERPER_API_KEY,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlrequest.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
            continue

        news_items = data.get("news", []) if isinstance(data, dict) else []
        for item in news_items:
            link = item.get("link", "")
            if not link or link in seen_urls:
                continue
            seen_urls.add(link)
            all_items.append({
                "title": item.get("title", ""),
                "link": link,
                "snippet": item.get("snippet", ""),
                "source": item.get("source", ""),
                "date": item.get("date", ""),
                "image_url": item.get("imageUrl", ""),
            })

    return all_items


def build_scheme_search_query(scheme_name: str = None, query: str = None, state: str = None) -> str:
    base = query.strip() if query else ""
    if scheme_name:
        base = f"{scheme_name} scheme eligibility benefits apply online"
    if not base:
        base = "women and child welfare schemes in India"

    scope = "central and state government schemes India"
    if state:
        scope = f"{scope} {state}"

    return f"{base} {scope} site:gov.in OR site:nic.in"


def format_government_sources(sources: list) -> str:
    lines = []
    for i, src in enumerate(sources, 1):
        title = src.get("title") or "Official source"
        snippet = src.get("snippet") or ""
        link = src.get("link") or ""
        lines.append(f"{i}. {title}\n   {snippet}\n   {link}")
    return "\n".join(lines)


def nutrition_advice(category: str, vegetarian: bool = False, language: str = "en") -> str:
    ai = get_client()
    lang_map = {
        "en": "English",
        "hi": "Hindi",
        "ta": "Tamil",
        "te": "Telugu",
        "kn": "Kannada",
        "ml": "Malayalam",
        "mr": "Marathi",
        "gu": "Gujarati",
        "bn": "Bengali",
        "pa": "Punjabi",
        "or": "Odia",
        "as": "Assamese",
    }
    target_lang = lang_map.get((language or "en").lower(), "English")
    veg_note = " The person is vegetarian, so suggest only vegetarian options." if vegetarian else ""
    lang_instruction = f" Respond entirely in {target_lang}." if target_lang != "English" else ""
    prompt = f"""Provide detailed nutritional guidance for: {category}.{veg_note}{lang_instruction}

Include:
1. Recommended protein-rich foods
2. Iron-rich foods
3. Vitamin C rich foods
4. Vegetarian alternatives (if not already vegetarian)
5. Daily meal plan suggestion
6. Foods to avoid

IMPORTANT: Use plain text only. Do NOT use markdown formatting, headings (#, ##),
bold (**), italics (*), or bullet dashes (-). Use labelled lines like 'Protein:', 'Iron:' instead.
Format as clear, actionable advice for an Anganwadi worker to share."""

    if not ai:
        return get_offline_nutrition(category, vegetarian, language)

    try:
        response = _with_retry(lambda: ai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1500,
            temperature=0.5
        ))
        return response.choices[0].message.content
    except Exception:
        return get_offline_nutrition(category, vegetarian, language)


def scheme_info(scheme_name: str = None, query: str = None, state: str = None) -> str:
    ai = get_client()
    search_query = build_scheme_search_query(scheme_name, query, state)
    sources = serper_scheme_search(search_query)

    if sources and ai:
        # Sanitize each snippet to prevent prompt injection from scraped web content
        safe_sources = [
            {
                "title": _sanitize_external(s.get("title", ""), max_chars=200),
                "snippet": _sanitize_external(s.get("snippet", ""), max_chars=500),
                "link": s.get("link", ""),
            }
            for s in sources
        ]
        source_text = format_government_sources(safe_sources)
        safe_request = _sanitize_external(query or f"Provide scheme details for {scheme_name or 'women and child welfare'}", max_chars=300)
        safe_state = _sanitize_external(state or "India-wide", max_chars=100)
        prompt = f"""Use only the official government sources below to answer the request.
Request: {safe_request}
State focus: {safe_state}

Instructions:
1. Include only central/state government schemes relevant to India.
2. Do not include non-government programs.
3. Summarize eligibility, benefits, documents, application steps, and official portal links.
4. If state-specific information is missing in sources, say so clearly.
5. End with a 'Sources' section listing the official URLs.
6. IMPORTANT: Use plain text only. Do NOT use markdown formatting, headings (#, ##),
   bold (**), italics (*), or bullet dashes (-). Use labelled sections like
   'Eligibility:', 'Benefits:', 'Documents:', 'Steps:' on their own lines instead.

Official sources:
{source_text}
"""

        try:
            response = _with_retry(lambda: ai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.2
            ))
            return response.choices[0].message.content
        except Exception:
            return (
                "Official government sources found (AI summary unavailable):\n\n"
                f"{format_government_sources(sources)}"
            )

    if sources and not ai:
        return (
            "Official government sources found (AI summary unavailable):\n\n"
            f"{format_government_sources(sources)}"
        )

    if scheme_name:
        prompt = f"""Provide complete information about the Indian government scheme: {scheme_name}

Include:
1. Full name and description
2. Eligibility criteria
3. Benefits provided
4. Application process (step by step)
5. Required documents
6. Where to apply
7. Helpline numbers if available

IMPORTANT: Use plain text only. Do NOT use markdown formatting, headings (#, ##),
bold (**), italics (*), or bullet dashes (-). Use labelled sections like
'Eligibility:', 'Benefits:', 'Documents:', 'Steps:' on their own lines instead."""
    else:
        prompt = (query or "List all major government schemes for women and children in India.") + \
            " Use plain text only, no markdown formatting."

    if not ai:
        return get_offline_scheme_info(scheme_name)

    try:
        response = _with_retry(lambda: ai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1500,
            temperature=0.5
        ))
        return response.choices[0].message.content
    except Exception:
        return get_offline_scheme_info(scheme_name)


def get_offline_nutrition(category: str, vegetarian: bool, language: str = "en") -> str:
    data = {
        "infant": (
            "Infant Nutrition (0 to 12 months)\n\n"
            "0 to 6 months: Exclusive breastfeeding.\n"
            "6 to 8 months: Introduce mashed foods like dal, rice, and banana.\n"
            "Protein: Breast milk, mashed dal.\n"
            "Iron: Pureed green leafy vegetables, ragi porridge.\n"
            "Vitamin C: Diluted orange juice, tomato soup.\n"
            "Tip: Feed 2 to 3 times daily alongside breast milk."
        ),
        "toddler": (
            "Toddler Nutrition (1 to 3 years)\n\n"
            "Protein: Dal, paneer, eggs, milk, soybean.\n"
            "Iron: Spinach, jaggery, ragi, dates, pomegranate.\n"
            "Vitamin C: Amla, orange, guava, lemon.\n"
            "Vegetarian options: Tofu, rajma, chole, peanuts.\n"
            "Meals: 3 main meals and 2 snacks daily.\n"
            "Tip: Include at least one green vegetable daily."
        ),
        "pregnant": (
            "Pregnant Women Nutrition\n\n"
            "Protein: Dal, milk, paneer, eggs, nuts.\n"
            "Iron: Spinach, beetroot, dates, jaggery, pomegranate.\n"
            "Vitamin C: Amla, orange, lemon, guava.\n"
            "Folic Acid: Green leafy vegetables, citrus fruits.\n"
            "Calcium: Milk, curd, ragi, sesame.\n"
            "Avoid: Raw papaya, excessive caffeine, raw eggs.\n"
            "Tip: Take IFA tablets as prescribed."
        ),
        "lactating": (
            "Lactating Mother Nutrition\n\n"
            "Protein: Dal, milk, paneer, eggs, fish, nuts.\n"
            "Iron: Spinach, jaggery, dates, garden cress seeds.\n"
            "Vitamin C: Amla, orange, guava, tomato.\n"
            "Galactagogues: Fenugreek, garlic, oats, fennel.\n"
            "Hydration: Drink 10 to 12 glasses of water daily.\n"
            "Tip: Eat 500 extra calories per day while breastfeeding."
        ),
    }
    return data.get(category, "Category not found. Options: infant, toddler, pregnant, lactating")


def get_offline_scheme_info(scheme_name: str = None) -> str:
    schemes = {
        "POSHAN Abhiyaan": (
            "POSHAN Abhiyaan (PM's Overarching Scheme for Holistic Nourishment)\n\n"
            "Eligibility: All children from 0 to 6 years, and pregnant and lactating mothers.\n"
            "Benefits: Nutrition support, growth monitoring, and supplementary nutrition.\n"
            "Process: Register at the nearest Anganwadi center.\n"
            "Target: Reduce stunting, underweight, and anemia."
        ),
        "PM Matru Vandana Yojana": (
            "PM Matru Vandana Yojana (PMMVY)\n\n"
            "Eligibility: Pregnant women registering their first live birth, age 19 and above.\n"
            "Benefits: Rs 5,000 paid in 3 installments directly to the bank account.\n"
            "Process: Register at an Anganwadi or health center with Aadhaar, bank account, and MCP card.\n"
            "Documents: Aadhaar card, bank passbook, MCP card."
        ),
        "Janani Suraksha Yojana": (
            "Janani Suraksha Yojana (JSY)\n\n"
            "Eligibility: Pregnant women from BPL (Below Poverty Line) families.\n"
            "Benefits: Rs 1,400 for rural areas or Rs 1,000 for urban areas upon institutional delivery.\n"
            "Process: Register with an ASHA or ANM worker and deliver at a government hospital.\n"
            "Documents: BPL card, Aadhaar card, JSY card."
        ),
        "PMAY": (
            "Pradhan Mantri Awas Yojana (PMAY)\n\n"
            "Eligibility: EWS, LIG, or MIG families who do not own a pucca house.\n"
            "Benefits: Subsidy up to Rs 2.67 lakh for house construction or purchase.\n"
            "Process: Apply online at pmaymis.gov.in or visit a Common Service Centre.\n"
            "Documents: Aadhaar card, income proof, land documents."
        ),
    }
    if scheme_name and scheme_name in schemes:
        return schemes[scheme_name]
    return "\n\n".join(schemes.values())
