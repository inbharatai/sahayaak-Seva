import os
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException
from utils.ai import chat_completion, get_client
from utils.audit import log_action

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
