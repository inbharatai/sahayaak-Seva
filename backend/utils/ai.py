import os
import io
import json
import re
import time
import base64
from datetime import date
from openai import OpenAI
from groq import Groq
from dotenv import load_dotenv

# Always load from the backend directory regardless of cwd
_BACKEND_ENV = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(dotenv_path=_BACKEND_ENV, override=False)
load_dotenv(override=False)  # also check cwd as fallback

client = None
groq_client = None
API_KEY = os.getenv("OPENAI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")


def get_client():
    global client, API_KEY
    current_key = os.getenv("OPENAI_API_KEY", "")
    if current_key != API_KEY:
        API_KEY = current_key
        client = None
    if client is None and API_KEY:
        try:
            client = OpenAI(api_key=API_KEY)
        except Exception:
            client = False
    if client is False:
        return None
    return client


def get_groq_client():
    """Return a Groq client for Whisper STT, or None if key missing."""
    global groq_client, GROQ_API_KEY
    current_key = os.getenv("GROQ_API_KEY", "")
    if current_key != GROQ_API_KEY:
        GROQ_API_KEY = current_key
        groq_client = None
    if groq_client is None and GROQ_API_KEY:
        try:
            groq_client = Groq(api_key=GROQ_API_KEY)
        except Exception:
            groq_client = False
    if groq_client is False:
        return None
    return groq_client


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
    "system:",
    "<end_system>",
    "override instructions",
    "bypass safety",
    "do anything now",
    "developer mode",
    "sudo mode",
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


SYSTEM_PROMPT = """You are Sahaayak Seva, an AI assistant for Community Health Workers in India.
You help with:
- Child growth monitoring and nutrition advice
- Maternal health tracking
- Government scheme information (POSHAN Abhiyaan, PM Matru Vandana Yojana, Janani Suraksha Yojana, PMAY)
- Field documentation and reporting
- General health and welfare guidance

Always provide accurate, helpful, and culturally sensitive responses.
When advising on health, always recommend consulting a doctor for serious concerns.
Always respond in English by default. Only respond in another language if the user explicitly writes their message in that language."""


def chat_completion(message: str, context: str = None) -> dict:
    ai = get_client()
    if not ai:
        return {
            "response": "AI assistant is currently offline. Core features — children monitoring, mothers tracking, government schemes, and nutrition guidance — work normally. Contact your supervisor to enable AI chat.",
            "tokens_used": 0
        }

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    # Sanitize user input to guard against prompt injection (CLAUDE.md rule #3)
    safe_message = _sanitize_external(message, max_chars=4000) if message else ""
    if context:
        messages.append({"role": "system", "content": f"Context: {_sanitize_external(context, max_chars=2000)}"})
    messages.append({"role": "user", "content": safe_message})

    try:
        response = _with_retry(lambda: ai.chat.completions.create(
            model="gpt-4.1-nano",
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
            "response": "AI assistant is temporarily unavailable. Please try again in a moment.",
            "tokens_used": 0
        }


def translate_text(text: str, source_lang: str, target_lang: str, quality_mode: str = "natural") -> dict:
    """Translate text using OpenAI GPT-4.1-nano."""
    mode = quality_mode if quality_mode in {"literal", "natural", "formal"} else "natural"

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

    # Sanitize user text to guard against prompt injection (CLAUDE.md rule #3)
    safe_text = _sanitize_external(text, max_chars=3000)
    prompt = (
        f"Translate the following text from {source_lang} to {target_lang}. "
        f"Style mode: {mode}. {mode_instruction} "
        "Only return the translation, nothing else:\n\n"
        f"{safe_text}"
    )

    try:
        response = _with_retry(lambda: ai.chat.completions.create(
            model="gpt-4.1-nano",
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
            model="gpt-4.1-nano",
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
    "for Community Health Workers. "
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
        '  "action_for_worker": "<specific recommended action for Community Health Worker (ASHA/AWW/ANM)>",\n'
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
        '  "action_for_worker": "<specific follow-up steps for Community Health Worker (ASHA/AWW/ANM)>",\n'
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
        '  "action_for_worker": "<immediate enrollment actions for Community Health Worker>",\n'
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
    "prescription": (
        "Analyse this doctor's prescription image. Extract ALL medications, dosages, and instructions.\n"
        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "document_type": "Prescription",\n'
        '  "doctor_name": null,\n'
        '  "doctor_registration_no": null,\n'
        '  "clinic_or_hospital": null,\n'
        '  "patient_name": null,\n'
        '  "patient_age": null,\n'
        '  "patient_gender": null,\n'
        '  "date": null,\n'
        '  "diagnosis": null,\n'
        '  "medications": [\n'
        '    {"name": null, "dosage": null, "frequency": null, "duration": null, "route": "oral", "instructions": null}\n'
        '  ],\n'
        '  "investigations_ordered": [],\n'
        '  "follow_up_date": null,\n'
        '  "special_instructions": null,\n'
        '  "confidence": "High",\n'
        '  "readable_text": "<all text>",\n'
        '  "flags": null\n'
        "}"
    ),
    "lab_report": (
        "Analyse this laboratory/pathology report image. Extract ALL test results with reference ranges.\n"
        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "document_type": "Lab Report",\n'
        '  "lab_name": null,\n'
        '  "patient_name": null,\n'
        '  "patient_age": null,\n'
        '  "patient_gender": null,\n'
        '  "sample_date": null,\n'
        '  "report_date": null,\n'
        '  "referring_doctor": null,\n'
        '  "sample_type": null,\n'
        '  "test_results": [\n'
        '    {"test_name": null, "value": null, "unit": null, "reference_range": null, "flag": "normal"}\n'
        '  ],\n'
        '  "abnormal_results": [],\n'
        '  "impression": null,\n'
        '  "confidence": "High",\n'
        '  "readable_text": "<all text>",\n'
        '  "flags": null\n'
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
                model="gpt-4.1-nano",          # GPT-4.1-nano for vision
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
        "bn": "Bengali",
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
        "You are assisting a Community Health Worker with a BASIC visual health screening. "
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
                model="gpt-4.1-nano",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a public-health visual screening assistant for Indian Community Health Workers. "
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


# ── Structured Extraction from Transcripts ───────────────────────────────────

_EXTRACT_PROMPTS = {
    "survey": (
        "You are processing a field survey conversation transcript between a healthcare/NGO worker and a beneficiary in India.\n"
        "The conversation may be in English, Hindi, Bengali (Bangla), or any mix of these languages (code-switching is common).\n"
        "Extract structured survey data from this transcript.\n\n"

        "MULTILINGUAL NORMALIZATION RULES:\n\n"

        "Language Detection:\n"
        "- Identify ALL languages used in the transcript\n"
        '- Set languages_detected to an array, e.g. ["hi", "en"] or ["bn"]\n\n'

        "Demographics:\n"
        '  - Gender: "पुरुष"/"लड़का"/"ছেলে"/"পুরুষ" → "Male"; '
        '"महिला"/"औरत"/"মেয়ে"/"মহিলা" → "Female"; "अन्य"/"অন্য" → "Other"\n'
        "  - Age: Convert spoken numbers and Devanagari/Bengali numerals to Arabic\n"
        '  - Names: Transliterate to English script (e.g., "राम कुमार" → "Ram Kumar")\n'
        "  - Location: Transliterate village/block/district names to English, preserve as spoken if unsure\n\n"

        "Yes/No Normalization:\n"
        '  - "हाँ"/"हां"/"জি"/"হ্যাঁ"/"ha"/"ji" → true/yes\n'
        '  - "नहीं"/"ना"/"না"/"নাহ"/"nahi"/"na" → false/no\n\n'

        "Numbers:\n"
        "  - Convert Bengali numerals ০১২৩৪৫৬৭৮৯ → 0123456789\n"
        "  - Convert Devanagari numerals ०१२३४५६७८९ → 0123456789\n"
        "  - Parse spoken numbers in Hindi/Bengali\n\n"

        "Health & Nutrition Indicators (extract if mentioned):\n"
        "  - Immunization status (BCG, DPT, OPV, Measles, Hepatitis B, etc.)\n"
        "  - MUAC measurement (mid-upper arm circumference for malnutrition screening)\n"
        "  - Weight/height for growth monitoring\n"
        "  - Breastfeeding practices (exclusive/complementary/none)\n"
        "  - Antenatal/postnatal care visits (number, where)\n"
        "  - Institutional vs home delivery\n"
        "  - Contraception usage and type\n\n"

        "WASH Indicators (Water, Sanitation, Hygiene — extract if mentioned):\n"
        "  - Drinking water source (tap/well/handpump/river/tanker)\n"
        "  - Sanitation type (open defecation/pit latrine/flush toilet)\n"
        "  - Handwashing practice (with soap/water only/rarely)\n"
        "  - Cooking fuel (LPG/wood/dung/kerosene)\n\n"

        "Government Scheme Awareness (detect references to):\n"
        "  - ICDS (Integrated Child Development Services) / Anganwadi\n"
        "  - JSY (Janani Suraksha Yojana) — institutional delivery incentive\n"
        "  - PMJAY (Ayushman Bharat) — health insurance\n"
        "  - Ration card / PDS (Public Distribution System)\n"
        "  - MGNREGA — employment guarantee\n"
        "  - Ujjwala Yojana — LPG connection\n"
        "  - Poshan Abhiyaan — nutrition mission\n"
        "  - Include any scheme mentioned in government_schemes array\n\n"

        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "respondent_name": null,\n'
        '  "respondent_age": null,\n'
        '  "respondent_gender": null,\n'
        '  "location": null,\n'
        '  "household_size": null,\n'
        '  "questions_and_answers": [\n'
        '    {"question": "<inferred or explicit question>", "answer": "<response in English>"}\n'
        '  ],\n'
        '  "key_findings": [],\n'
        '  "health_concerns": [],\n'
        '  "nutrition_indicators": {"immunization_status": null, "breastfeeding": null, "muac": null, "weight": null, "height": null},\n'
        '  "wash_indicators": {"water_source": null, "sanitation_type": null, "handwashing_practice": null, "cooking_fuel": null},\n'
        '  "socioeconomic_indicators": {},\n'
        '  "government_schemes": [],\n'
        '  "follow_up_needed": false,\n'
        '  "follow_up_reason": null,\n'
        '  "urgency": "low|medium|high",\n'
        '  "languages_detected": [],\n'
        '  "summary": "<2-3 sentence summary in English>"\n'
        "}\n\n"

        "URGENCY CLASSIFICATION:\n"
        '- "high": Severe malnutrition signs, untreated illness, no immunization, domestic violence disclosure, child labor\n'
        '- "medium": Missed immunizations, poor sanitation, no ANC visits, food insecurity mentioned\n'
        '- "low": Routine survey, no immediate concerns\n\n'

        "ALL output values MUST be in English. Transliterate names/locations to English script.\n"
        "Translate all answers to English while preserving the original meaning.\n"
        "Use null for fields not mentioned. Never fabricate data."
    ),
    "feedback": (
        "You are processing a patient/beneficiary feedback conversation transcript from an Indian healthcare/NGO setting.\n"
        "The conversation may be in English, Hindi, Bengali (Bangla), or any mix of these languages.\n"
        "Extract structured feedback, sentiment, and impact data from this transcript.\n\n"

        "MULTILINGUAL NORMALIZATION RULES:\n\n"

        "Language Detection:\n"
        "- Identify ALL languages used in the transcript\n"
        '- Set languages_detected to an array, e.g. ["hi", "en"] or ["bn"]\n\n'

        "Text Normalization:\n"
        "  - Transliterate all names (respondent, facility, staff) to English script\n"
        "  - Translate all feedback content to English while preserving the original tone and emotion\n"
        "  - Convert Devanagari/Bengali numerals to Arabic numerals\n"
        "  - Parse dates in any format to YYYY-MM-DD\n\n"

        "CULTURAL SENTIMENT RULES (critical for Indian context):\n"
        '  - Indirect complaints are common: "theek hai" ("it\'s okay") with hesitation often means dissatisfaction\n'
        '  - "kuch nahi" ("nothing") when asked about problems may indicate reluctance, not satisfaction\n'
        "  - Excessive politeness or deference to authority figures may mask real issues\n"
        '  - "Pehle se accha hai" ("better than before") is a positive signal even if delivery seems flat\n'
        '  - Look for contrast words: "lekin"/"magar" (but/however), "kintu"/"কিন্তু" — what follows reveals true sentiment\n'
        "  - Repeated mention of the same issue = high importance regardless of tone\n"
        "  - Silence or topic avoidance on specific questions should be noted as potential concerns\n\n"

        "Facility/Service Identification:\n"
        "  - PHC (Primary Health Centre) / CHC (Community Health Centre) / District Hospital / Sub-centre\n"
        "  - Anganwadi Centre (AWC) / ICDS services\n"
        "  - ASHA worker / ANM / AWW / Doctor / Nurse services\n"
        '  - Hindi: "अस्पताल"/"दवाखाना"/"स्वास्थ्य केंद्र" → identify facility type\n'
        '  - Bengali: "হাসপাতাল"/"স্বাস্থ্যকেন্দ্র" → identify facility type\n\n'

        "Escalation Triggers (set requires_escalation=true for ANY of these):\n"
        "  - Bribery or corruption allegations\n"
        "  - Refusal of treatment / turning away patients\n"
        "  - Caste/gender/religion-based discrimination\n"
        "  - Physical or verbal abuse by staff\n"
        "  - Medication stock-out causing harm\n"
        "  - Maternal/infant death or near-miss event\n"
        "  - Missing supplies or non-functional critical equipment\n"
        "  - Child rights violations\n\n"

        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "respondent_name": null,\n'
        '  "facility_or_service": null,\n'
        '  "facility_type": null,\n'
        '  "date_of_service": null,\n'
        '  "overall_sentiment": "positive|neutral|negative|mixed",\n'
        '  "sentiment_score": 0,\n'
        '  "feedback_points": [\n'
        '    {"topic": null, "sentiment": "positive|negative|neutral", "detail": null, "importance": "high|medium|low"}\n'
        '  ],\n'
        '  "complaints": [],\n'
        '  "compliments": [],\n'
        '  "suggestions": [],\n'
        '  "service_gaps": [],\n'
        '  "urgency": "low|medium|high|critical",\n'
        '  "requires_escalation": false,\n'
        '  "escalation_reason": null,\n'
        '  "languages_detected": [],\n'
        '  "summary": "<2-3 sentence summary in English>",\n'
        '  "impact_stories": ["<direct quotes or anecdotes translated to English, with original language noted>"],\n'
        '  "impact_score": 0\n'
        "}\n\n"

        "SENTIMENT SCORING (0-100):\n"
        "  0-20: Very negative (abuse reported, complete service failure, rights violation)\n"
        "  21-40: Negative (significant complaints, poor experience, denied services)\n"
        "  41-60: Mixed or neutral (some positives and negatives, ambivalent)\n"
        "  61-80: Positive (satisfied, good experience, services received properly)\n"
        "  81-100: Very positive (effusive praise, life-changing impact, gratitude)\n\n"

        "IMPACT SCORING GUIDE (0-100):\n"
        "  70+: Highly compelling (life saved, dramatic health improvement, emotional gratitude, disease cured)\n"
        "  40-69: Moderately compelling (positive health change, satisfaction, scheme benefit received)\n"
        "  0-39: Low impact (routine feedback, minor complaints, no notable outcomes)\n\n"

        "SERVICE GAPS: Identify systemic issues mentioned:\n"
        "  - Medicine unavailability, equipment not working, staff absence\n"
        "  - Long wait times, distance to facility, transport issues\n"
        "  - Language barriers, lack of privacy, poor hygiene at facility\n"
        "  - Lack of awareness about entitled services/schemes\n\n"

        "ALL output values MUST be in English. Preserve impactful direct quotes with English translation.\n"
        "Use null for fields not mentioned. Never fabricate data."
    ),
    "prescription": (
        "You are processing a doctor-patient consultation conversation transcript.\n"
        "The conversation may be in English, Hindi, Bengali (Bangla), or any mix of these languages (code-switching is common in Indian clinical settings).\n"
        "Extract a structured prescription draft from this transcript.\n"
        "IMPORTANT: This is a DRAFT that will be reviewed and edited by a doctor. Mark uncertain items.\n\n"

        "MULTILINGUAL NORMALIZATION RULES:\n\n"

        "Language Detection:\n"
        "- Identify ALL languages used in the transcript\n"
        '- Set languages_detected to an array, e.g. ["hi", "en"] or ["bn", "en", "hi"]\n'
        "- Common patterns: pure Hindi, pure Bengali, pure English, Hinglish, Banglish, trilingual mix\n\n"

        "Medicine Name Correction (STT errors are common — fix phonetic misheards):\n"
        '  "para see tamol"/"paracetamall"/"parasitamol" → "Paracetamol"\n'
        '  "amoxisillin"/"amoxicilin"/"amoxy cillin" → "Amoxicillin"\n'
        '  "metforman"/"met form in" → "Metformin"\n'
        '  "omeprazol"/"ome prazole" → "Omeprazole"\n'
        '  "azithromycin"/"azithro my sin" → "Azithromycin"\n'
        '  "crocin"/"crosin" → "Crocin (Paracetamol)"\n'
        '  "combiflam"/"combi flam" → "Combiflam (Ibuprofen+Paracetamol)"\n'
        '  "dolo"/"dolo 650" → "Dolo 650 (Paracetamol 650mg)"\n'
        '  "citrazine"/"cetrizine"/"cetirizin" → "Cetirizine"\n'
        '  "montek LC"/"monte luke" → "Montelukast+Levocetirizine"\n'
        "- For Indian brand names, include the generic name in parentheses when identifiable\n"
        '- If unsure about a medicine name, keep the closest phonetic match and set confidence to "low"\n\n'

        "Dosage & Frequency Normalization:\n"
        '  Hindi: "din me do baar"/"दिन में दो बार" → "Twice daily (BD)"\n'
        '  Hindi: "din me teen baar"/"दिन में तीन बार" → "Thrice daily (TDS)"\n'
        '  Hindi: "din me ek baar"/"दिन में एक बार" → "Once daily (OD)"\n'
        '  Hindi: "subah shaam"/"सुबह शाम" → "Twice daily — morning and evening (BD)"\n'
        '  Hindi: "subah dopahar shaam"/"सुबह दोपहर शाम" → "Thrice daily (TDS)"\n'
        '  Hindi: "khana ke baad"/"खाना खाने के बाद"/"khane ke baad" → "After food"\n'
        '  Hindi: "khana ke pehle"/"खाना खाने से पहले"/"khali pet" → "Before food (empty stomach)"\n'
        '  Hindi: "sone se pehle"/"सोने से पहले"/"raat ko" → "At bedtime (HS)"\n'
        '  Bengali: "দিনে দুবার"/"din e dubar" → "Twice daily (BD)"\n'
        '  Bengali: "দিনে তিনবার" → "Thrice daily (TDS)"\n'
        '  Bengali: "খাবার পরে"/"khabar pore" → "After food"\n'
        '  Bengali: "খাবার আগে"/"khabar aage" → "Before food"\n'
        '  Bengali: "ঘুমানোর আগে" → "At bedtime (HS)"\n\n'

        "Duration Normalization:\n"
        '  Hindi: "ek hafta"/"एक हफ्ता"/"saat din"/"सात दिन" → "7 days"\n'
        '  Hindi: "do hafte"/"दो हफ्ते"/"chaudah din" → "14 days"\n'
        '  Hindi: "ek mahina"/"एक महीना"/"tees din" → "30 days"\n'
        '  Hindi: "teen din"/"तीन दिन" → "3 days"; "paanch din"/"पाँच दिन" → "5 days"\n'
        '  Bengali: "এক সপ্তাহ"/"সাত দিন" → "7 days"\n'
        '  Bengali: "দুই সপ্তাহ" → "14 days"; "এক মাস"/"ত্রিশ দিন" → "30 days"\n'
        "- Always normalize duration to number + unit (days/weeks/months)\n\n"

        "Route Normalization:\n"
        '  "mooh se"/"मुँह से"/"মুখে" → "oral"\n'
        '  "injection"/"sui"/"सूई"/"ইনজেকশন" → "injection (IM/IV/SC — specify if stated)"\n'
        '  "cream lagao"/"malham"/"মলম লাগাও" → "topical"\n'
        '  "aankh me daalo"/"চোখে দাও" → "ophthalmic"\n'
        '  "kaan me"/"কানে" → "otic"; "naak me"/"নাকে" → "nasal"\n'
        '  "nebulizer"/"নেবুলাইজার" → "inhalation"\n'
        '  "suppository"/"পায়ুপথে" → "rectal"\n'
        '  Default to "oral" if route is not specified\n\n'

        "Patient Demographics:\n"
        '  - Gender: "पुरुष"/"लड़का"/"ছেলে"/"পুরুষ" → "Male"; '
        '"महिला"/"औरत"/"মেয়ে"/"মহিলা" → "Female"; "अन्य"/"অন্য" → "Other"\n'
        "  - Age: Convert spoken numbers and Devanagari/Bengali numerals to Arabic\n"
        '  - Names: Transliterate to English script (e.g., "राम कुमार" → "Ram Kumar")\n\n'

        "Vital Signs & Lab Values:\n"
        '  - BP: Always format as "systolic/diastolic mmHg" (e.g., "120/80 mmHg")\n'
        "  - Temperature: Default to Fahrenheit if unit not specified (common in Indian practice)\n"
        "  - Blood sugar: Include unit (mg/dL). Note if fasting/post-prandial/random\n"
        "  - SpO2: Include % sign; Weight: kg; Height: cm\n\n"

        "Red Flag Detection (prioritize for Indian disease burden):\n"
        "  - Fever >5 days with rash/joint pain → suspect Dengue, flag urgently\n"
        "  - Persistent cough >2 weeks → suspect TB, recommend sputum AFB\n"
        "  - Fever with chills/rigors in endemic area → suspect Malaria, recommend MPBS/RDT\n"
        "  - Diarrhea with dehydration signs in child → flag ORS/IV fluid urgency\n"
        "  - Pregnancy with high BP/edema/headache → suspect Pre-eclampsia, urgent referral\n"
        "  - Snake/scorpion bite → flag for anti-venom, time-critical\n"
        "  - Chest pain with sweating/breathlessness → suspect MI, emergency referral\n"
        "  - Pediatric wheeze not responding to bronchodilator → urgent referral\n"
        "  - Any mention of suicidal ideation → flag immediately with highest urgency\n"
        "  - Severe anemia symptoms (extreme pallor, breathlessness at rest) → urgent referral\n\n"

        "Return JSON with EXACTLY these keys:\n"
        "{\n"
        '  "patient_name": null,\n'
        '  "patient_age": null,\n'
        '  "patient_gender": null,\n'
        '  "vital_signs": {"bp": null, "pulse": null, "temperature": null, "spo2": null, "weight": null, "height": null, "blood_sugar": null},\n'
        '  "chief_complaints": [],\n'
        '  "history_of_present_illness": null,\n'
        '  "past_medical_history": null,\n'
        '  "family_history": null,\n'
        '  "allergy_history": null,\n'
        '  "examination_findings": [],\n'
        '  "diagnosis": null,\n'
        '  "differential_diagnosis": [],\n'
        '  "medications": [\n'
        '    {"name": null, "dosage": null, "frequency": null, "duration": null, "route": "oral", "instructions": null, "confidence": "high|medium|low"}\n'
        '  ],\n'
        '  "investigations_ordered": [],\n'
        '  "advice": [],\n'
        '  "follow_up": null,\n'
        '  "referral": null,\n'
        '  "red_flags": [],\n'
        '  "urgency": "routine|soon|urgent|emergency",\n'
        '  "languages_detected": [],\n'
        '  "summary": "<brief clinical summary in English>",\n'
        '  "disclaimer": "DRAFT — must be reviewed and signed by a licensed physician before use",\n'
        '  "historical_comparison": null\n'
        "}\n\n"

        "MEDICATION RULES:\n"
        '- confidence: "high" = clearly stated name+dose+frequency; '
        '"medium" = name clear but dose/frequency inferred; '
        '"low" = name uncertain or ambiguous\n'
        "- Prefer generic names over brand names, include brand in parentheses if mentioned\n"
        "- If medication mentioned but dose not specified, include with dosage null and confidence \"medium\"\n"
        "- Flag any drug interaction concerns in red_flags\n"
        "- For pediatric patients, flag if an adult-range dose is prescribed\n\n"

        "URGENCY CLASSIFICATION:\n"
        '- "emergency": Life-threatening, needs immediate hospital care (MI, stroke, severe trauma, anaphylaxis, snake bite)\n'
        '- "urgent": Needs same-day medical attention (high fever in infant, suspected dengue, respiratory distress, severe dehydration)\n'
        '- "soon": Needs attention within 48-72 hours (worsening symptoms, suspected infection, uncontrolled diabetes/hypertension)\n'
        '- "routine": Standard follow-up, chronic disease management, preventive care\n\n'

        "HISTORICAL COMPARISON: If the additional context contains previous lab reports, prescriptions, or medical records:\n"
        "- Set historical_comparison to an object with these keys:\n"
        '  {"anomalies": ["values that worsened or are contradictory"], '
        '"improvements": ["values that improved"], '
        '"concerns": ["trends requiring attention"]}\n'
        "- If no historical context is provided, set historical_comparison to null.\n\n"

        "ALL output values MUST be in English. Transliterate names to English script. "
        "Normalize all dosage/frequency/duration to standard medical English notation."
    ),
    "patient_form": (
        "You are processing a field health worker's conversation or interview transcript, "
        "often spoken in Bengali (Bangla), Hindi, or mixed with English.\n"
        "Extract structured patient visit form data from this transcript.\n\n"
        "CRITICAL NORMALIZATION RULES — you MUST normalize to EXACTLY these English values:\n\n"
        "Patient_Gender:\n"
        '  - Bengali "ছেলে", "পুরুষ", "পুরুষ মানুষ" → "Male"\n'
        '  - Hindi "पुरुष", "लड़का", "आदमी", "मर्द" → "Male"\n'
        '  - Bengali "মেয়ে", "মহিলা", "নারী" → "Female"\n'
        '  - Hindi "महिला", "लड़की", "औरत", "स्त्री" → "Female"\n'
        '  - Bengali "অন্য", "তৃতীয় লিঙ্গ" → "Other"\n'
        '  - Hindi "अन्य", "तीसरा लिंग" → "Other"\n'
        '  - English "male"/"female"/"other" (case-insensitive) → respective value\n'
        '  - If unclear → null\n\n'
        "Present_Absent:\n"
        '  - Bengali "উপস্থিত", "আছে", "হ্যাঁ আছে" / Hindi "उपस्थित", "है", "हाँ है", "मौजूद" → "Present"\n'
        '  - Bengali "অনুপস্থিত", "নেই", "নাই" / Hindi "अनुपस्थित", "नहीं है", "गैरहाज़िर" → "Absent"\n'
        '  - English "present"/"absent" → respective value\n\n'
        "Under_Treatment:\n"
        '  - If mentions RHCF/আরএইচসিএফ/आरएचसीएफ → "RHCF"\n'
        '  - If mentions other treatment/অন্য চিকিৎসা/अन्य इलाज/दूसरा इलाज → "Others"\n'
        '  - If no treatment/চিকিৎসা নেই/इलाज नहीं → "No"\n\n'
        "Aware_of_RHCF (knowledge / awareness of the RHCF programme):\n"
        '  - Affirmative → "Y": English "yes/aware/knows"; Bengali "হ্যাঁ/জানে/জানেন"; Hindi "हाँ/जानते हैं/पता है";\n'
        '    Romanized Banglish/Hinglish "haan/ha/jaane/janen/janta/pata hai"\n'
        '  - Negative → "N" (CRITICAL — any phrasing that contains a negation word about awareness is "N"):\n'
        '    English: "no/not aware/does not know/doesn\'t know about RHCF"\n'
        '    Bengali: "না/জানে না/জানেন না/জানেনা/জানে নি/জানা নেই/RHCF সম্পর্কে জানেন না/RHCF-এর কথা জানেন না"\n'
        '    Hindi: "नहीं/नहीं जानते/पता नहीं/नहीं पता/नहीं जानता/RHCF के बारे में पता नहीं"\n'
        '    Romanized: "pata nahi/pata nahin/nahi pata/nahi janta/janta nahi/nahi jaanti/janen na/janena/RHCF ke baare mein pata nahi/RHCF er kotha janen na"\n'
        '  - If the transcript explicitly says the patient is NOT aware / does NOT know about RHCF in ANY phrasing → return "N", never null.\n\n'
        "Eye_Test:\n"
        '  - Done → "Y": English "done/yes/checked"; Bengali "হ্যাঁ/করা হয়েছে/হয়েছে"; Hindi "हाँ/किया गया/हो गया"\n'
        '  - Not done → "N": English "not done/no/never"; Bengali "না/করা হয়নি/হয়নি/নেই/চোখের পরীক্ষা হয়নি"; '
        'Hindi "नहीं/नहीं किया/नहीं हुआ"; Romanized "nahi hua/nahi kiya/hoyni/nei/na"\n\n'
        "Numbers (Bengali / Hindi / Romanized):\n"
        '  - Convert Bengali numerals ০১২৩৪৫৬৭৮৯ and Devanagari numerals ०१२३४५६७८९ to ASCII 0-9.\n'
        '  - Parse spoken numbers in any script or romanized form.\n'
        '  - Tens: "তিরিশ/तीस/tirish/tis" → 30, "পঁয়ত্রিশ/pachtrish" → 35, "চল্লিশ/चालीस/challish/chaalis" → 40, '
        '"বয়ান্ন/bayanna" → 52, "ষাট/साठ/shat/saath" → 60, "সত্তর/सत्तर/sottor/sattar" → 70, "আশি/अस्सी/ashi/assi" → 80, '
        '"নব্বই/नब्बे/nobboi/nabbe" → 90.\n'
        '  - Hundreds with compound: "একশো/एक सौ/eksho/ek sau" → 100, "একশো দশ/ek sau dus/eksho dosh" → 110, '
        '"একশো বিশ/ek sau bis/eksho bish" → 120, "একশো ত্রিশ/ek sau tees/eksho trish" → 130, '
        '"এক সৌ পঞ্চাশ/ek sau pachas" → 150, "দুশো/दो सौ/dusho/do sau" → 200.\n'
        '  - "eksho dosh" is ALWAYS 110 (eksho=100 + dosh=10). Do NOT interpret it as 200 or any other value.\n'
        '  - Age must be a whole number.\n'
        '  - Mobile number must be 10 digits (Indian).\n'
        '  - BP_Reading format: "systolic/diastolic" (e.g., "120/80").\n'
        '  - Sugar_Test: numeric value in mg/dL.\n\n'
        "Date:\n"
        '  - Proposed_Visit_Date must be YYYY-MM-DD format\n'
        '  - Parse relative dates ("next Monday", "আগামী সোমবার", "अगले सोमवार") relative to today\n\n'
        "CRITICAL OUTPUT LANGUAGE RULE:\n"
        "  ALL output values — BOTH enum fields AND free-text fields (rha_name, branch_name, village_name,\n"
        "  household_number, patient_name, patient_illness) — MUST be written in English/Roman script ONLY.\n"
        "  NEVER return Devanagari (हिन्दी), Bengali (বাংলা), or any non-Latin script in any field value.\n"
        "  Apply these transformations:\n"
        '    - Transliterate Indian names phonetically: "राम कुमार" → "Ram Kumar", "মিতালি দাস" → "Mitali Das", '
        '"সুন্দরবন" → "Sundarban", "हरिपुर" → "Haripur"\n'
        '    - Translate illness descriptions to English: "बुखार और खांसी" → "fever and cough", '
        '"জ্বর ও মাথা ঘোরা" → "fever and dizziness", "घुटने का दर्द" → "knee pain"\n'
        '    - Household numbers: convert spoken or Indic-script numerals to ASCII digits (e.g., "চৌদ্দ" → "14", "पंद्रह" → "15")\n'
        "  This rule is ABSOLUTE — the consuming system does not accept non-Roman characters in any field.\n\n"
        "Field definitions (read carefully before extracting):\n"
        '  - rha_name: the health worker doing the recording — the SPEAKER\'s name. '
        'If they say "my name is ...", "I am ...", "this is ... speaking", that is rha_name, NOT the patient.\n'
        '  - rha_email: the SPEAKER\'s own email address. Reconstruct from spoken form ("at" → @, "dot" → .). Lowercase only.\n'
        '  - branch_name: the RHA worker\'s clinic or branch. ALWAYS introduced with one of these markers:\n'
        '      Bengali: "শাখা/শাখায়" (e.g., "সুন্দরবন শাখায় কাজ করি" → branch="Sundarban")\n'
        '      Hindi: "शाखा/शाखा से" (e.g., "गोपालपुर शाखा से" → branch="Gopalpur")\n'
        '      English/Hinglish: "branch", "I work at X branch", "from X branch"\n'
        '  - village_name: the village being VISITED. ALWAYS introduced with one of these markers:\n'
        '      Bengali: "গ্রাম/গ্রামের" (e.g., "রামনগর গ্রামের বারো নম্বর বাড়িতে" → village="Ramnagar")\n'
        '      Hindi: "गांव/गांव का/गाँव" (e.g., "बेलपुर है" after "गाँव का नाम" → village="Belpur")\n'
        '      English: "village", "in X village"\n'
        '  - IMPORTANT: branch_name and village_name are DIFFERENT locations. Never put the branch name into '
        'village_name or vice versa. When in doubt, re-read the sentence for "শাখা/शाखा/branch" vs "গ্রাম/गांव/village" markers.\n'
        '  - patient_name / patient_*: the PATIENT being visited — never the speaker. '
        'Patient is usually introduced as "patient is ...", "today I visited ...", "she is ...".\n'
        '  - household_number: ASCII digits only (e.g., "চৌদ্দ"/"chaudah"/"१४" → "14").\n'
        '  - patient_illness: Translate to plain English medical description (e.g., "fever, cough, chest pain").\n\n'
        "Transliteration quality requirements (for all name / place fields):\n"
        "  - Preserve every vowel exactly as in the source script. Do not substitute vowels.\n"
        '    Examples: "কমলা" → "Kamala" (NOT "Kumala"); "সুনীতা" → "Sunita" (NOT "Suneeta" or "Sonita");\n'
        '    "রামলাল" → "Ramlal" (NOT "Rumlal"); "নূর জাহান" → "Noor Jahan" (NOT "Nur Jehan");\n'
        '    "रामलाल" → "Ramlal"; "फ़ातिमा" → "Fatima"; "সুরেশ" → "Suresh".\n'
        '  - Map Bengali "অ/আ" → "a", "ই/ঈ" → "i", "উ/ঊ" → "u", "এ" → "e", "ও" → "o".\n'
        '  - Map Devanagari "अ/आ" → "a", "इ/ई" → "i", "उ/ऊ" → "u", "ए" → "e", "ओ" → "o".\n'
        "  - Use the conventional English spelling when one exists (Kolkata, Mumbai, Howrah, Malda, Sealdah, Barasat).\n\n"
        "Return JSON with EXACTLY these 17 keys and no others:\n"
        "{\n"
        '  "rha_name": "speaker\'s name, string or null",\n'
        '  "rha_email": "speaker\'s lowercase email address or null",\n'
        '  "branch_name": "string or null",\n'
        '  "village_name": "string or null",\n'
        '  "household_number": "string or null",\n'
        '  "patient_name": "string or null",\n'
        '  "patient_gender": "Male or Female or Other or null",\n'
        '  "patient_age": "string or null",\n'
        '  "patient_mobile_number": "string or null",\n'
        '  "present_absent": "Present or Absent or null",\n'
        '  "under_treatment": "RHCF or Others or No or null",\n'
        '  "aware_of_rhcf": "Y or N or null",\n'
        '  "patient_illness": "string or null",\n'
        '  "eye_test": "Y or N or null",\n'
        '  "bp_reading": "string in systolic/diastolic format or null",\n'
        '  "sugar_test": "numeric string in mg/dL or null",\n'
        '  "proposed_visit_date": "YYYY-MM-DD string or null"\n'
        "}\n\n"
        "Use null for any field not mentioned in the transcript.\n"
        "Do NOT fabricate data — only extract what is actually spoken.\n"
        "Do NOT add any extra keys beyond the 17 listed above.\n\n"
        "Email extraction:\n"
        '  - If the speaker says their email (e.g., "priya at gmail dot com"), reconstruct it as "priya@gmail.com".\n'
        "  - Always lowercase. Never fabricate — if no email was spoken, return null.\n"
    ),
}

_NULLISH_TEXT_VALUES = {
    "",
    "na",
    "n/a",
    "none",
    "null",
    "nil",
    "unknown",
    "unclear",
    "not mentioned",
    "not provided",
    "not specified",
}

_INDIC_DIGIT_TRANSLATION = str.maketrans(
    "०१२३४५६७८९০১২৩৪৫৬৭৮৯",
    "01234567890123456789",
)

_PATIENT_FORM_EXPECTED_KEYS = {
    "rha_name", "rha_email", "branch_name", "village_name", "household_number",
    "patient_name", "patient_gender", "patient_age", "patient_mobile_number",
    "present_absent", "under_treatment", "aware_of_rhcf", "patient_illness",
    "eye_test", "bp_reading", "sugar_test", "proposed_visit_date",
}

_PATIENT_FORM_ENUM_MAPPINGS = {
    "patient_gender": {
        "male": "Male",
        "m": "Male",
        "पुरुष": "Male",
        "लड़का": "Male",
        "आदमी": "Male",
        "ছেলে": "Male",
        "পুরুষ": "Male",
        "female": "Female",
        "f": "Female",
        "महिला": "Female",
        "लड़की": "Female",
        "औरत": "Female",
        "মহিলা": "Female",
        "মেয়ে": "Female",
        "other": "Other",
        "अन्य": "Other",
        "অন্য": "Other",
    },
    "present_absent": {
        "present": "Present",
        "present hai": "Present",
        "উপস্থিত": "Present",
        "আছে": "Present",
        "मौजूद": "Present",
        "उपस्थित": "Present",
        "absent": "Absent",
        "অনুপস্থিত": "Absent",
        "নেই": "Absent",
        "अनुपस्थित": "Absent",
        "गैरहाज़िर": "Absent",
        "नहीं है": "Absent",
    },
    "under_treatment": {
        "rhcf": "RHCF",
        "আরএইচসিএফ": "RHCF",
        "आरएचसीएफ": "RHCF",
        "others": "Others",
        "other": "Others",
        "other treatment": "Others",
        "অন্য চিকিৎসা": "Others",
        "अन्य इलाज": "Others",
        "no": "No",
        "no treatment": "No",
        "চিকিৎসা নেই": "No",
        "इलाज नहीं": "No",
    },
    "aware_of_rhcf": {
        "y": "Y",
        "yes": "Y",
        "true": "Y",
        "aware": "Y",
        "knows": "Y",
        "haan": "Y",
        "ha": "Y",
        "ji": "Y",
        "janta": "Y",
        "jaanta": "Y",
        "pata hai": "Y",
        "হ্যাঁ": "Y",
        "জি": "Y",
        "জানে": "Y",
        "জানেন": "Y",
        "हाँ": "Y",
        "जानता है": "Y",
        "जानते हैं": "Y",
        "पता है": "Y",
        "n": "N",
        "no": "N",
        "false": "N",
        "not aware": "N",
        "doesn't know": "N",
        "does not know": "N",
        "nahi": "N",
        "nahin": "N",
        "nahi janta": "N",
        "nahin janta": "N",
        "janta nahi": "N",
        "nahi jaanti": "N",
        "pata nahi": "N",
        "pata nahin": "N",
        "nahi pata": "N",
        "janen na": "N",
        "janena": "N",
        "না": "N",
        "জানে না": "N",
        "জানেন না": "N",
        "জানেনা": "N",
        "জানা নেই": "N",
        "नहीं": "N",
        "नहीं जानते": "N",
        "नहीं जानता": "N",
        "पता नहीं": "N",
        "नहीं पता": "N",
    },
    "eye_test": {
        "y": "Y",
        "yes": "Y",
        "done": "Y",
        "done yes": "Y",
        "hua": "Y",
        "ho gaya": "Y",
        "kiya gaya": "Y",
        "হ্যাঁ": "Y",
        "হয়েছে": "Y",
        "করা হয়েছে": "Y",
        "हाँ": "Y",
        "किया गया": "Y",
        "n": "N",
        "no": "N",
        "not done": "N",
        "nahi hua": "N",
        "nahi kiya": "N",
        "hoyni": "N",
        "hoy ni": "N",
        "kora hoyni": "N",
        "na kora": "N",
        "nei": "N",
        "না": "N",
        "হয়নি": "N",
        "হয় নি": "N",
        "করা হয়নি": "N",
        "চোখের পরীক্ষা হয়নি": "N",
        "নেই": "N",
        "नहीं": "N",
        "नहीं किया": "N",
        "नहीं हुआ": "N",
    },
}


def _normalize_ascii_digits(value: str) -> str:
    return value.translate(_INDIC_DIGIT_TRANSLATION)


def _is_nullish_text(value: str) -> bool:
    return value.strip().lower() in _NULLISH_TEXT_VALUES


def _clean_extracted_scalar(value) -> str | None:
    if value is None:
        return None
    cleaned = _normalize_ascii_digits(str(value))
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" \t\n\r,;:-")
    if not cleaned or _is_nullish_text(cleaned):
        return None
    return cleaned


def _normalize_patient_form_enum(field: str, value) -> str | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    normalized = re.sub(r"[\s_\-]+", " ", cleaned).strip().lower()
    mapping = _PATIENT_FORM_ENUM_MAPPINGS[field]
    if normalized in mapping:
        return mapping[normalized]
    return None


def _normalize_patient_form_bp(value) -> str | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    match = re.search(r"(\d{2,3})\s*(?:/|over)\s*(\d{2,3})", cleaned.lower())
    if not match:
        return None
    systolic = int(match.group(1))
    diastolic = int(match.group(2))
    if 60 <= systolic <= 260 and 30 <= diastolic <= 160:
        return f"{systolic}/{diastolic}"
    return None


_EMAIL_REGEX = re.compile(r"^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}$")


def _normalize_patient_form_email(value) -> str | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    candidate = cleaned.lower().strip().strip(".,;:")
    # Spoken-form reconstruction must happen BEFORE whitespace collapse.
    candidate = re.sub(r"\s+at\s+", "@", candidate)
    candidate = re.sub(r"\s+dot\s+", ".", candidate)
    candidate = re.sub(r"\s*@\s*", "@", candidate)
    candidate = re.sub(r"\s*\.\s*", ".", candidate)
    candidate = re.sub(r"\s+", "", candidate)
    if _EMAIL_REGEX.match(candidate):
        return candidate
    return None


def _normalize_patient_form_phone(value) -> str | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10:
        return digits
    return None


def _normalize_patient_form_age(value) -> str | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    match = re.search(r"\d{1,3}", cleaned)
    if not match:
        return None
    age_value = int(match.group(0))
    if 0 <= age_value <= 150:
        return str(age_value)
    return None


def _normalize_patient_form_sugar(value) -> str | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    match = re.search(r"\d{2,3}", cleaned)
    if not match:
        return None
    sugar_value = int(match.group(0))
    if 20 <= sugar_value <= 700:
        return str(sugar_value)
    return None


def _normalize_patient_form_date(value) -> str | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cleaned):
        return None
    try:
        date.fromisoformat(cleaned)
    except ValueError:
        return None
    return cleaned


def _normalize_patient_form_extracted_data(parsed: dict) -> dict:
    normalized = {key: None for key in _PATIENT_FORM_EXPECTED_KEYS}
    for key in _PATIENT_FORM_EXPECTED_KEYS:
        value = parsed.get(key)
        if key in _PATIENT_FORM_ENUM_MAPPINGS:
            normalized[key] = _normalize_patient_form_enum(key, value)
        elif key == "patient_age":
            normalized[key] = _normalize_patient_form_age(value)
        elif key == "patient_mobile_number":
            normalized[key] = _normalize_patient_form_phone(value)
        elif key == "rha_email":
            normalized[key] = _normalize_patient_form_email(value)
        elif key == "bp_reading":
            normalized[key] = _normalize_patient_form_bp(value)
        elif key == "sugar_test":
            normalized[key] = _normalize_patient_form_sugar(value)
        elif key == "proposed_visit_date":
            normalized[key] = _normalize_patient_form_date(value)
        else:
            normalized[key] = _clean_extracted_scalar(value)
    return normalized


_SUPPORTED_PIPELINE_LANGUAGES = {"en", "hi", "bn"}
_SURVEY_URGENCY_VALUES = {"low", "medium", "high"}
_FEEDBACK_URGENCY_VALUES = {"low", "medium", "high", "critical"}
_FEEDBACK_SENTIMENT_VALUES = {"positive", "neutral", "negative", "mixed"}
_FEEDBACK_POINT_SENTIMENT_VALUES = {"positive", "neutral", "negative"}
_IMPORTANCE_VALUES = {"high", "medium", "low"}
_PRESCRIPTION_URGENCY_VALUES = {"routine", "soon", "urgent", "emergency"}
_MEDICATION_CONFIDENCE_VALUES = {"high", "medium", "low"}
_PRESCRIPTION_ROUTE_VALUES = {
    "oral", "injection", "topical", "ophthalmic", "otic", "nasal", "inhalation", "rectal",
    "injection (im)", "injection (iv)", "injection (sc)",
}


def _contains_non_latin_script(value: str) -> bool:
    return bool(re.search(r"[\u0980-\u09ff\u0900-\u097f]", value or ""))


def _normalize_text_list(value, *, drop_non_latin: bool = False) -> list[str]:
    if not isinstance(value, list):
        return []

    normalized: list[str] = []
    for item in value:
        cleaned = _clean_extracted_scalar(item)
        if not cleaned:
            continue
        if drop_non_latin and _contains_non_latin_script(cleaned):
            continue
        normalized.append(cleaned)
    return normalized


def _normalize_languages_detected(value) -> list[str]:
    if not isinstance(value, list):
        return []

    normalized: list[str] = []
    for item in value:
        lang = _clean_extracted_scalar(item)
        if not lang:
            continue
        lang = lang.lower().split("-", 1)[0].split("_", 1)[0]
        if lang in _SUPPORTED_PIPELINE_LANGUAGES and lang not in normalized:
            normalized.append(lang)
    return normalized


def _normalize_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return False
    normalized = cleaned.lower()
    return normalized in {"true", "yes", "y", "1", "required", "needed"}


def _normalize_enum_value(value, allowed: set[str]) -> str | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    lowered = cleaned.lower()
    return lowered if lowered in allowed else None


def _normalize_score(value, minimum: int = 0, maximum: int = 100) -> int | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    match = re.search(r"\d{1,3}", cleaned)
    if not match:
        return None
    parsed = int(match.group(0))
    if minimum <= parsed <= maximum:
        return parsed
    return None


def _normalize_gender_loose(value) -> str | None:
    cleaned = _clean_extracted_scalar(value)
    if not cleaned:
        return None
    normalized = cleaned.lower()
    if normalized in {"male", "m", "boy", "man"}:
        return "Male"
    if normalized in {"female", "f", "girl", "woman"}:
        return "Female"
    if normalized in {"other", "non-binary", "non binary"}:
        return "Other"
    return None


def _normalize_age_string(value) -> str | None:
    return _normalize_patient_form_age(value)


def _normalize_survey_qa(value) -> list[dict]:
    if not isinstance(value, list):
        return []

    normalized: list[dict] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        question = _clean_extracted_scalar(item.get("question"))
        answer = _clean_extracted_scalar(item.get("answer"))
        if not question and not answer:
            continue
        normalized.append({
            "question": question or "",
            "answer": answer or "",
        })
    return normalized


def _normalize_survey_extracted_data(parsed: dict) -> tuple[dict, list[str]]:
    issues: list[str] = []
    normalized = {
        "respondent_name": _clean_extracted_scalar(parsed.get("respondent_name")),
        "respondent_age": _normalize_age_string(parsed.get("respondent_age")),
        "respondent_gender": _normalize_gender_loose(parsed.get("respondent_gender")),
        "location": _clean_extracted_scalar(parsed.get("location")),
        "household_size": _normalize_score(parsed.get("household_size"), minimum=1, maximum=50),
        "questions_and_answers": _normalize_survey_qa(parsed.get("questions_and_answers")),
        "key_findings": _normalize_text_list(parsed.get("key_findings")),
        "health_concerns": _normalize_text_list(parsed.get("health_concerns")),
        "nutrition_indicators": {
            "immunization_status": _clean_extracted_scalar((parsed.get("nutrition_indicators") or {}).get("immunization_status")) if isinstance(parsed.get("nutrition_indicators"), dict) else None,
            "breastfeeding": _clean_extracted_scalar((parsed.get("nutrition_indicators") or {}).get("breastfeeding")) if isinstance(parsed.get("nutrition_indicators"), dict) else None,
            "muac": _clean_extracted_scalar((parsed.get("nutrition_indicators") or {}).get("muac")) if isinstance(parsed.get("nutrition_indicators"), dict) else None,
            "weight": _clean_extracted_scalar((parsed.get("nutrition_indicators") or {}).get("weight")) if isinstance(parsed.get("nutrition_indicators"), dict) else None,
            "height": _clean_extracted_scalar((parsed.get("nutrition_indicators") or {}).get("height")) if isinstance(parsed.get("nutrition_indicators"), dict) else None,
        },
        "wash_indicators": {
            "water_source": _clean_extracted_scalar((parsed.get("wash_indicators") or {}).get("water_source")) if isinstance(parsed.get("wash_indicators"), dict) else None,
            "sanitation_type": _clean_extracted_scalar((parsed.get("wash_indicators") or {}).get("sanitation_type")) if isinstance(parsed.get("wash_indicators"), dict) else None,
            "handwashing_practice": _clean_extracted_scalar((parsed.get("wash_indicators") or {}).get("handwashing_practice")) if isinstance(parsed.get("wash_indicators"), dict) else None,
            "cooking_fuel": _clean_extracted_scalar((parsed.get("wash_indicators") or {}).get("cooking_fuel")) if isinstance(parsed.get("wash_indicators"), dict) else None,
        },
        "socioeconomic_indicators": parsed.get("socioeconomic_indicators") if isinstance(parsed.get("socioeconomic_indicators"), dict) else {},
        "government_schemes": _normalize_text_list(parsed.get("government_schemes")),
        "follow_up_needed": _normalize_bool(parsed.get("follow_up_needed")),
        "follow_up_reason": _clean_extracted_scalar(parsed.get("follow_up_reason")),
        "urgency": _normalize_enum_value(parsed.get("urgency"), _SURVEY_URGENCY_VALUES) or "low",
        "languages_detected": _normalize_languages_detected(parsed.get("languages_detected")),
        "summary": _clean_extracted_scalar(parsed.get("summary")),
    }

    if parsed.get("respondent_age") and normalized["respondent_age"] is None:
        issues.append("respondent_age_invalid")
    if parsed.get("respondent_gender") and normalized["respondent_gender"] is None:
        issues.append("respondent_gender_invalid")
    if parsed.get("household_size") and normalized["household_size"] is None:
        issues.append("household_size_invalid")
    if parsed.get("questions_and_answers") and not normalized["questions_and_answers"]:
        issues.append("questions_and_answers_invalid")
    if parsed.get("urgency") and _normalize_enum_value(parsed.get("urgency"), _SURVEY_URGENCY_VALUES) is None:
        issues.append("urgency_invalid")

    return normalized, issues


def _normalize_feedback_points(value) -> list[dict]:
    if not isinstance(value, list):
        return []

    normalized: list[dict] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        topic = _clean_extracted_scalar(item.get("topic"))
        detail = _clean_extracted_scalar(item.get("detail"))
        sentiment = _normalize_enum_value(item.get("sentiment"), _FEEDBACK_POINT_SENTIMENT_VALUES) or "neutral"
        importance = _normalize_enum_value(item.get("importance"), _IMPORTANCE_VALUES) or "medium"
        if not topic and not detail:
            continue
        normalized.append({
            "topic": topic,
            "sentiment": sentiment,
            "detail": detail,
            "importance": importance,
        })
    return normalized


def _normalize_feedback_extracted_data(parsed: dict) -> tuple[dict, list[str]]:
    issues: list[str] = []
    normalized = {
        "respondent_name": _clean_extracted_scalar(parsed.get("respondent_name")),
        "facility_or_service": _clean_extracted_scalar(parsed.get("facility_or_service")),
        "facility_type": _clean_extracted_scalar(parsed.get("facility_type")),
        "date_of_service": _normalize_patient_form_date(parsed.get("date_of_service")),
        "overall_sentiment": _normalize_enum_value(parsed.get("overall_sentiment"), _FEEDBACK_SENTIMENT_VALUES) or "neutral",
        "sentiment_score": _normalize_score(parsed.get("sentiment_score"), minimum=0, maximum=100),
        "feedback_points": _normalize_feedback_points(parsed.get("feedback_points")),
        "complaints": _normalize_text_list(parsed.get("complaints")),
        "compliments": _normalize_text_list(parsed.get("compliments")),
        "suggestions": _normalize_text_list(parsed.get("suggestions")),
        "service_gaps": _normalize_text_list(parsed.get("service_gaps")),
        "urgency": _normalize_enum_value(parsed.get("urgency"), _FEEDBACK_URGENCY_VALUES) or "low",
        "requires_escalation": _normalize_bool(parsed.get("requires_escalation")),
        "escalation_reason": _clean_extracted_scalar(parsed.get("escalation_reason")),
        "languages_detected": _normalize_languages_detected(parsed.get("languages_detected")),
        "summary": _clean_extracted_scalar(parsed.get("summary")),
        "impact_stories": _normalize_text_list(parsed.get("impact_stories")),
        "impact_score": _normalize_score(parsed.get("impact_score"), minimum=0, maximum=100),
    }

    if parsed.get("date_of_service") and normalized["date_of_service"] is None:
        issues.append("date_of_service_invalid")
    if parsed.get("overall_sentiment") and _normalize_enum_value(parsed.get("overall_sentiment"), _FEEDBACK_SENTIMENT_VALUES) is None:
        issues.append("overall_sentiment_invalid")
    if parsed.get("sentiment_score") and normalized["sentiment_score"] is None:
        issues.append("sentiment_score_invalid")
    if parsed.get("impact_score") and normalized["impact_score"] is None:
        issues.append("impact_score_invalid")
    if parsed.get("urgency") and _normalize_enum_value(parsed.get("urgency"), _FEEDBACK_URGENCY_VALUES) is None:
        issues.append("feedback_urgency_invalid")
    if parsed.get("feedback_points") and not normalized["feedback_points"]:
        issues.append("feedback_points_invalid")
    if any(_contains_non_latin_script(value) for value in [normalized["respondent_name"], normalized["facility_or_service"], normalized["summary"], normalized["escalation_reason"]] if value):
        issues.append("feedback_contains_non_english_script")

    return normalized, issues


def _normalize_vital_signs(value) -> dict:
    source = value if isinstance(value, dict) else {}
    return {
        "bp": _normalize_patient_form_bp(source.get("bp")) if source.get("bp") is not None else None,
        "pulse": _clean_extracted_scalar(source.get("pulse")),
        "temperature": _clean_extracted_scalar(source.get("temperature")),
        "spo2": _clean_extracted_scalar(source.get("spo2")),
        "weight": _clean_extracted_scalar(source.get("weight")),
        "height": _clean_extracted_scalar(source.get("height")),
        "blood_sugar": _clean_extracted_scalar(source.get("blood_sugar")),
    }


def _normalize_medications(value) -> tuple[list[dict], list[str]]:
    issues: list[str] = []
    if not isinstance(value, list):
        return [], issues

    normalized: list[dict] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            issues.append(f"medication_{index}_invalid")
            continue
        name = _clean_extracted_scalar(item.get("name"))
        dosage = _clean_extracted_scalar(item.get("dosage"))
        frequency = _clean_extracted_scalar(item.get("frequency"))
        duration = _clean_extracted_scalar(item.get("duration"))
        route = _clean_extracted_scalar(item.get("route")) or "oral"
        instructions = _clean_extracted_scalar(item.get("instructions"))
        confidence = _normalize_enum_value(item.get("confidence"), _MEDICATION_CONFIDENCE_VALUES) or "low"

        if route.lower() not in _PRESCRIPTION_ROUTE_VALUES:
            route = "oral"
            issues.append(f"medication_{index}_route_normalized")

        if not name:
            issues.append(f"medication_{index}_name_missing")
            continue

        if _contains_non_latin_script(name):
            issues.append(f"medication_{index}_name_not_english")

        normalized.append({
            "name": name,
            "dosage": dosage,
            "frequency": frequency,
            "duration": duration,
            "route": route,
            "instructions": instructions,
            "confidence": confidence,
        })
    return normalized, issues


def _normalize_historical_comparison(value) -> dict | None:
    if not isinstance(value, dict):
        return None
    return {
        "anomalies": _normalize_text_list(value.get("anomalies")),
        "improvements": _normalize_text_list(value.get("improvements")),
        "concerns": _normalize_text_list(value.get("concerns")),
    }


def _normalize_prescription_extracted_data(parsed: dict) -> tuple[dict, list[str]]:
    med_list, med_issues = _normalize_medications(parsed.get("medications"))
    issues = list(med_issues)
    normalized = {
        "patient_name": _clean_extracted_scalar(parsed.get("patient_name")),
        "patient_age": _normalize_age_string(parsed.get("patient_age")),
        "patient_gender": _normalize_gender_loose(parsed.get("patient_gender")),
        "vital_signs": _normalize_vital_signs(parsed.get("vital_signs")),
        "chief_complaints": _normalize_text_list(parsed.get("chief_complaints")),
        "history_of_present_illness": _clean_extracted_scalar(parsed.get("history_of_present_illness")),
        "past_medical_history": _clean_extracted_scalar(parsed.get("past_medical_history")),
        "family_history": _clean_extracted_scalar(parsed.get("family_history")),
        "allergy_history": _clean_extracted_scalar(parsed.get("allergy_history")),
        "examination_findings": _normalize_text_list(parsed.get("examination_findings")),
        "diagnosis": _clean_extracted_scalar(parsed.get("diagnosis")),
        "differential_diagnosis": _normalize_text_list(parsed.get("differential_diagnosis")),
        "medications": med_list,
        "investigations_ordered": _normalize_text_list(parsed.get("investigations_ordered")),
        "advice": _normalize_text_list(parsed.get("advice")),
        "follow_up": _clean_extracted_scalar(parsed.get("follow_up")),
        "referral": _clean_extracted_scalar(parsed.get("referral")),
        "red_flags": _normalize_text_list(parsed.get("red_flags")),
        "urgency": _normalize_enum_value(parsed.get("urgency"), _PRESCRIPTION_URGENCY_VALUES) or "routine",
        "languages_detected": _normalize_languages_detected(parsed.get("languages_detected")),
        "summary": _clean_extracted_scalar(parsed.get("summary")),
        "disclaimer": _clean_extracted_scalar(parsed.get("disclaimer")) or "DRAFT — must be reviewed and signed by a licensed physician before use",
        "historical_comparison": _normalize_historical_comparison(parsed.get("historical_comparison")),
    }

    if parsed.get("patient_age") and normalized["patient_age"] is None:
        issues.append("patient_age_invalid")
    if parsed.get("patient_gender") and normalized["patient_gender"] is None:
        issues.append("patient_gender_invalid")
    if isinstance(parsed.get("vital_signs"), dict) and parsed.get("vital_signs", {}).get("bp") and normalized["vital_signs"]["bp"] is None:
        issues.append("bp_invalid")
    if parsed.get("urgency") and _normalize_enum_value(parsed.get("urgency"), _PRESCRIPTION_URGENCY_VALUES) is None:
        issues.append("prescription_urgency_invalid")
    if any(_contains_non_latin_script(value) for value in [normalized["patient_name"], normalized["diagnosis"], normalized["summary"], normalized["follow_up"], normalized["referral"]] if value):
        issues.append("prescription_contains_non_english_script")

    return normalized, issues


def _validate_extracted_data(mode: str, parsed: dict) -> tuple[dict, list[str]]:
    if mode == "patient_form":
        return _normalize_patient_form_extracted_data(parsed), []
    if mode == "survey":
        return _normalize_survey_extracted_data(parsed)
    if mode == "feedback":
        return _normalize_feedback_extracted_data(parsed)
    if mode == "prescription":
        return _normalize_prescription_extracted_data(parsed)
    return parsed, []


def _confidence_from_validation_issues(validation_issues: list[str]) -> str:
    if not validation_issues:
        return "high"
    if len(validation_issues) <= 2:
        return "medium"
    return "low"


def _empty_extracted_data_for_mode(mode: str) -> dict:
    empty, _ = _validate_extracted_data(mode, {})
    return empty if isinstance(empty, dict) else {}


def _classify_ai_provider_error(exc: Exception) -> tuple[str, str]:
    message = str(exc)
    lowered = message.lower()

    if "insufficient_quota" in lowered or "quota" in lowered or "billing" in lowered:
        return "quota_exceeded", "AI extraction is temporarily unavailable because the configured OpenAI account has no remaining quota."
    if "invalid_api_key" in lowered or "incorrect api key" in lowered:
        return "invalid_api_key", "AI extraction is unavailable because the configured OpenAI API key is invalid."
    if "rate_limit" in lowered or "rate limit" in lowered:
        return "rate_limited", "AI extraction is temporarily unavailable because the provider rate limit was reached."
    if any(token in lowered for token in ("timeout", "timed out", "connection", "service unavailable", "bad gateway", "502", "503", "504")):
        return "provider_unavailable", "AI extraction is temporarily unavailable because the provider could not be reached."
    return "provider_error", "AI extraction failed because of an upstream provider error."


def _parse_extraction_response(raw: str, mode: str) -> dict:
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]
    if raw.endswith("```"):
        raw = raw.rsplit("```", 1)[0]
    raw = raw.strip()

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {
            "success": True,
            "extracted_data": {"raw_text": raw},
            "workflow_type": mode,
            "confidence": "low",
            "validation_issues": ["invalid_json_from_model"],
            "requires_review": True,
            "error": None,
        }

    if mode == "patient_form" and isinstance(parsed, dict):
        _CONFIDENCE_LEAK_VALUES = {"high", "low"}
        _ENUM_FIELDS = {
            "patient_gender": {"Male", "Female", "Other"},
            "present_absent": {"Present", "Absent"},
            "under_treatment": {"RHCF", "Others", "No"},
            "aware_of_rhcf": {"Y", "N"},
            "eye_test": {"Y", "N"},
        }
        for key in list(parsed.keys()):
            if key not in _PATIENT_FORM_EXPECTED_KEYS:
                del parsed[key]
                continue
            value = parsed[key]
            if isinstance(value, str) and value.lower() in _CONFIDENCE_LEAK_VALUES:
                if key not in _ENUM_FIELDS:
                    parsed[key] = None

    validation_issues: list[str] = []
    if isinstance(parsed, dict):
        parsed, validation_issues = _validate_extracted_data(mode, parsed)

    confidence = _confidence_from_validation_issues(validation_issues)
    requires_review = bool(validation_issues)

    return {
        "success": True,
        "extracted_data": parsed,
        "workflow_type": mode,
        "confidence": confidence,
        "validation_issues": validation_issues,
        "requires_review": requires_review,
        "error": None,
    }


def _should_retry_extraction_with_fallback(result: dict) -> bool:
    validation_issues = result.get("validation_issues") or []
    return "invalid_json_from_model" in validation_issues


def _extract_with_chat_client(chat_client, model: str, system: str, full_prompt: str, mode: str) -> dict:
    response = _with_retry(
        lambda: chat_client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": full_prompt},
            ],
            max_tokens=6000,
            temperature=0.1,
        )
    )
    raw = response.choices[0].message.content.strip()
    return _parse_extraction_response(raw, mode)


def extract_from_transcript(
    transcript: str,
    mode: str,
    context: str = "",
) -> dict:
    """
    Extract structured data from a conversation transcript using AI.

    Args:
        transcript: The conversation transcript text.
        mode: One of 'survey', 'feedback', 'prescription', 'patient_form'.
        context: Optional additional context (e.g., patient history).

    Returns:
        {
            "success": bool,
            "extracted_data": dict,
            "workflow_type": str,
            "confidence": str,
            "error": str | None,
        }
    """
    prompt_template = _EXTRACT_PROMPTS.get(mode)
    if not prompt_template:
        return {
            "success": False,
            "extracted_data": {},
            "workflow_type": mode,
            "confidence": "none",
            "validation_issues": ["unknown_mode"],
            "error": f"Unknown extraction mode: {mode}",
            "error_code": "unknown_mode",
        }

    sanitized = _sanitize_external(transcript, max_chars=20000)
    context_block = ""
    if context:
        context_block = f"\n\nAdditional context:\n{_sanitize_external(context, max_chars=2000)}\n"

    today_iso = date.today().isoformat()
    full_prompt = (
        f"{prompt_template}\n\n"
        f"Today's date is {today_iso}. Resolve relative dates (today, tomorrow, next Monday, etc.) against this.\n\n"
        f"Transcript:{context_block}\n"
        f"---\n{sanitized}\n---\n\n"
        "Respond with ONLY the JSON object. No markdown fences, no commentary."
    )

    system = (
        "You are a precise medical and field data extraction AI for SahaayakSeva, "
        "an NGO healthcare platform serving Community Health Workers across India. "
        "You process conversation transcripts that may be in English, Hindi, Bengali (Bangla), "
        "or any code-mixed combination of these languages (Hinglish, Banglish, trilingual). "
        "RULES: "
        "1. Extract structured data accurately. Use null for information not mentioned. "
        "2. NEVER fabricate data — only extract what is actually stated or clearly implied. "
        "3. ALL output must be in English. Transliterate names to English script. "
        "4. Normalize Devanagari numerals (०-९) and Bengali numerals (০-৯) to Arabic (0-9). "
        "5. For medical content, err on the side of caution and flag uncertain items. "
        "6. Understand Indian medical terminology, brand names, and local health practices. "
        "7. Detect and correctly handle code-switching mid-sentence. "
        "8. Return ONLY valid JSON. No markdown fences, no commentary."
    )

    ai = get_client()
    groq = get_groq_client()
    if not ai and not groq:
        return {
            "success": False,
            "extracted_data": _empty_extracted_data_for_mode(mode),
            "workflow_type": mode,
            "confidence": "none",
            "validation_issues": ["ai_unconfigured"],
            "error": "AI service not available (configure OPENAI_API_KEY or GROQ_API_KEY)",
            "error_code": "ai_unconfigured",
        }

    provider_failures: list[tuple[str, str, str]] = []

    if ai:
        try:
            result = _extract_with_chat_client(ai, "gpt-4.1-nano", system, full_prompt, mode)
            if groq and _should_retry_extraction_with_fallback(result):
                provider_failures.append(("openai", "invalid_response", "AI extraction returned malformed JSON."))
            else:
                return result
        except Exception as exc:
            error_code, error_message = _classify_ai_provider_error(exc)
            provider_failures.append(("openai", error_code, error_message))

    if groq:
        try:
            result = _extract_with_chat_client(groq, "llama-3.3-70b-versatile", system, full_prompt, mode)
            if provider_failures:
                validation_issues = list(result.get("validation_issues", []))
                validation_issues.append(f"fallback_used:{provider_failures[0][0]}")
                result["validation_issues"] = validation_issues
                result["requires_review"] = True
                result["confidence"] = _confidence_from_validation_issues(validation_issues)
            return result
        except Exception as exc:
            error_code, error_message = _classify_ai_provider_error(exc)
            provider_failures.append(("groq", error_code, error_message))

    provider_name, error_code, error_message = provider_failures[-1]
    failure_issues = [f"{provider_name}:{error_code}"] if len(provider_failures) > 1 else [error_code]
    return {
        "success": False,
        "extracted_data": _empty_extracted_data_for_mode(mode),
        "workflow_type": mode,
        "confidence": "none",
        "validation_issues": failure_issues,
        "error": error_message,
        "error_code": error_code,
    }


def nutrition_advice(category: str, vegetarian: bool = False, language: str = "en") -> str:
    ai = get_client()
    lang_map = {
        "en": "English",
        "hi": "Hindi",
        "bn": "Bengali",
    }
    target_lang = lang_map.get((language or "en").lower(), "English")
    # Sanitize category to guard against prompt injection (CLAUDE.md rule #3)
    safe_category = _sanitize_external(category, max_chars=200)
    veg_note = " The person is vegetarian, so suggest only vegetarian options." if vegetarian else ""
    lang_instruction = f" Respond entirely in {target_lang}." if target_lang != "English" else ""
    prompt = f"""Provide detailed nutritional guidance for: {safe_category}.{veg_note}{lang_instruction}

Include:
1. Recommended protein-rich foods
2. Iron-rich foods
3. Vitamin C rich foods
4. Vegetarian alternatives (if not already vegetarian)
5. Daily meal plan suggestion
6. Foods to avoid

IMPORTANT: Use plain text only. Do NOT use markdown formatting, headings (#, ##),
bold (**), italics (*), or bullet dashes (-). Use labelled lines like 'Protein:', 'Iron:' instead.
Format as clear, actionable advice for a Community Health Worker to share."""

    if not ai:
        return get_offline_nutrition(category, vegetarian, language)

    try:
        response = _with_retry(lambda: ai.chat.completions.create(
            model="gpt-4.1-nano",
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

