"""
End-to-end test: Transcribe → Translate → Extract (all 4 workflows)
Simulates a Bengali+English medical conversation through the full pipeline.
"""
import httpx
import json

BASE = "http://127.0.0.1:8005"
TIMEOUT = 60.0

# ── Step 0: Generate Bengali+English medical audio ────────────────────────────
from gtts import gTTS
import os

mixed_speech = (
    "শুনুন দিদি, ডাক্তারবাবু বলেছেন বাচ্চার pneumonia হয়েছে। "
    "amoxicillin syrup দিতে হবে, 125 mg per 5 ml, আড়াই ml করে দিনে তিনবার। "
    "আর সাথে পেরাসিটামল দেবেন, বুখার 100 degree এর ওপরে গেলে। "
    "ORS packet দিন, আধা লিটার জলে গুলে। "
    "patient এর নাম সুমিতা দেবী, age 28, weight সাড়ে সাত কেজি বাচ্চা। "
    "follow up তিন দিন পর করবেন। বুঝেছেন দিদি?"
)

print("=" * 70)
print("STEP 0: Generating Bengali+English medical audio")
print("=" * 70)
print(f"Text: {mixed_speech[:80]}...")
tts = gTTS(text=mixed_speech, lang="bn")
tts.save("_test_e2e.mp3")
fsize = os.path.getsize("_test_e2e.mp3") / 1024
print(f"Audio: _test_e2e.mp3 ({fsize:.0f} KB)\n")

# ── Step 1: Transcribe via /api/voice/transcribe-long ─────────────────────────
print("=" * 70)
print("STEP 1: Transcribe (Groq Whisper)")
print("=" * 70)
with open("_test_e2e.mp3", "rb") as f:
    r = httpx.post(
        f"{BASE}/api/voice/transcribe-long",
        files={"file": ("test.mp3", f, "audio/mpeg")},
        data={"language": "bn"},
        timeout=TIMEOUT,
    )
assert r.status_code == 200, f"Transcribe failed: {r.status_code} {r.text}"
transcribe_result = r.json()
transcript = transcribe_result["transcript"]
engine = transcribe_result["engine"]
print(f"Status: {r.status_code}")
print(f"Engine: {engine}")
print(f"Transcript: {transcript[:120]}...")
print()

# ── Step 2: Translate to English via /api/translation/ ────────────────────────
print("=" * 70)
print("STEP 2: Translate to English (GPT-4.1-nano)")
print("=" * 70)
r = httpx.post(
    f"{BASE}/api/translation/",
    json={"text": transcript, "target_lang": "en"},
    timeout=TIMEOUT,
)
assert r.status_code == 200, f"Translation failed: {r.status_code} {r.text}"
translation_result = r.json()
english_text = translation_result["translated_text"]
print(f"Status: {r.status_code}")
print(f"English: {english_text[:200]}...")
print()

# ── Step 3: Extract as Prescription ──────────────────────────────────────────
print("=" * 70)
print("STEP 3a: Extract → Prescription")
print("=" * 70)
r = httpx.post(
    f"{BASE}/api/voice/extract",
    json={"transcript": english_text, "mode": "prescription"},
    timeout=TIMEOUT,
)
assert r.status_code == 200, f"Prescription extract failed: {r.status_code} {r.text}"
prescription = r.json()
print(f"Status: {r.status_code}")
print(f"Confidence: {prescription.get('confidence')}")
data = prescription.get("extracted_data", {})
print(f"Patient: {data.get('patient_name', 'N/A')}")
print(f"Complaints: {data.get('chief_complaints', [])}")
meds = data.get("medications", [])
for m in meds[:3]:
    print(f"  Rx: {m.get('name', '?')} — {m.get('dosage', '?')} — {m.get('frequency', '?')} — {m.get('duration', '?')}")
print()

# ── Step 4: Extract as Survey ────────────────────────────────────────────────
print("=" * 70)
print("STEP 3b: Extract → Survey")
print("=" * 70)
r = httpx.post(
    f"{BASE}/api/voice/extract",
    json={"transcript": english_text, "mode": "survey"},
    timeout=TIMEOUT,
)
assert r.status_code == 200, f"Survey extract failed: {r.status_code} {r.text}"
survey = r.json()
print(f"Status: {r.status_code}")
print(f"Confidence: {survey.get('confidence')}")
sdata = survey.get("extracted_data", {})
print(f"Summary: {str(sdata.get('summary', 'N/A'))[:150]}")
qas = sdata.get("questions_and_answers", [])
for qa in qas[:3]:
    print(f"  Q: {qa.get('question', '?')[:60]}")
    print(f"  A: {qa.get('answer', '?')[:60]}")
print()

# ── Step 5: Extract as Patient Form ──────────────────────────────────────────
print("=" * 70)
print("STEP 3c: Extract → Patient Form")
print("=" * 70)
r = httpx.post(
    f"{BASE}/api/voice/extract",
    json={"transcript": english_text, "mode": "patient_form"},
    timeout=TIMEOUT,
)
assert r.status_code == 200, f"Patient form extract failed: {r.status_code} {r.text}"
form = r.json()
print(f"Status: {r.status_code}")
print(f"Confidence: {form.get('confidence')}")
fdata = form.get("extracted_data", {})
print(f"Patient: {fdata.get('patient_name', 'N/A')}")
print(f"Age: {fdata.get('patient_age', 'N/A')}")
print(f"Gender: {fdata.get('patient_gender', 'N/A')}")
print(f"Illness: {fdata.get('patient_illness', 'N/A')}")
print()

# ── Step 6: Extract as Feedback ──────────────────────────────────────────────
print("=" * 70)
print("STEP 3d: Extract → Feedback")
print("=" * 70)
r = httpx.post(
    f"{BASE}/api/voice/extract",
    json={"transcript": english_text, "mode": "feedback"},
    timeout=TIMEOUT,
)
assert r.status_code == 200, f"Feedback extract failed: {r.status_code} {r.text}"
feedback = r.json()
print(f"Status: {r.status_code}")
print(f"Confidence: {feedback.get('confidence')}")
fbdata = feedback.get("extracted_data", {})
print(f"Sentiment: {fbdata.get('overall_sentiment', 'N/A')}")
print(f"Summary: {str(fbdata.get('summary', 'N/A'))[:150]}")
points = fbdata.get("feedback_points", [])
for p in points[:3]:
    print(f"  - [{p.get('category', '?')}] {p.get('point', '?')[:60]}")
print()

# ── Cleanup ──────────────────────────────────────────────────────────────────
os.remove("_test_e2e.mp3")

print("=" * 70)
print("ALL 6 STEPS PASSED")
print("  1. Groq Whisper STT ✓")
print("  2. GPT-4.1-nano Translation → English ✓")
print("  3a. Prescription extraction ✓")
print("  3b. Survey extraction ✓")
print("  3c. Patient Form extraction ✓")
print("  3d. Feedback extraction ✓")
print("=" * 70)
