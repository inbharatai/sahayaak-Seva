"""
SahaayakSeva — Full Human-Like Feature Test  (v2 — correct field names)
Tests every API endpoint including AI, TTS, STT, OCR, News, Schemes, etc.
"""
import requests, json, io, os, wave
from pathlib import Path

BASE = "http://localhost:8005"
PASS = "✅"
FAIL = "❌"

results = []

def section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

VERBOSE = os.environ.get("VERBOSE", "0") == "1"

def test(label, ok, detail=""):
    icon = PASS if ok else FAIL
    if VERBOSE or not ok:
        msg = f"  {icon}  {label}"
        if detail:
            msg += f"\n       {str(detail)[:300]}"
        print(msg)
    else:
        print(f"  {icon}  {label}")
    results.append((label, ok))
    return ok

def _safe(r, method="json"):
    try:
        if method == "json":
            return r.json()
    except Exception:
        pass
    return {}

def _err(e):
    class E:
        status_code = 0
        text = str(e)
        content = b""
        def json(self): return {}
    return E()

def get(path, params=None):
    try:
        return requests.get(f"{BASE}{path}", params=params, timeout=35)
    except Exception as e:
        return _err(e)

def post(path, json_data=None, files=None, data=None, params=None):
    try:
        return requests.post(f"{BASE}{path}", json=json_data, files=files, data=data, params=params, timeout=40)
    except Exception as e:
        return _err(e)

def put(path, json_data):
    try:
        return requests.put(f"{BASE}{path}", json=json_data, timeout=20)
    except Exception as e:
        return _err(e)

def delete(path):
    try:
        return requests.delete(f"{BASE}{path}", timeout=20)
    except Exception as e:
        return _err(e)

# ── helpers ───────────────────────────────────────────────────────────────────

def make_wav_bytes():
    sample_rate = 16000
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sample_rate)
        wf.writeframes(b'\x00\x00' * sample_rate)  # 1 sec silence
    return buf.getvalue()

def make_tiny_jpeg():
    return bytes([
        0xFF,0xD8,0xFF,0xE0,0x00,0x10,0x4A,0x46,0x49,0x46,0x00,0x01,
        0x01,0x00,0x00,0x01,0x00,0x01,0x00,0x00,0xFF,0xDB,0x00,0x43,
        0x00,0x08,0x06,0x06,0x07,0x06,0x05,0x08,0x07,0x07,0x07,0x09,
        0x09,0x08,0x0A,0x0C,0x14,0x0D,0x0C,0x0B,0x0B,0x0C,0x19,0x12,
        0x13,0x0F,0x14,0x1D,0x1A,0x1F,0x1E,0x1D,0x1A,0x1C,0x1C,0x20,
        0x24,0x2E,0x27,0x20,0x22,0x2C,0x23,0x1C,0x1C,0x28,0x37,0x29,
        0x2C,0x30,0x31,0x34,0x34,0x34,0x1F,0x27,0x39,0x3D,0x38,0x32,
        0x3C,0x2E,0x33,0x34,0x32,0xFF,0xC0,0x00,0x0B,0x08,0x00,0x01,
        0x00,0x01,0x01,0x01,0x11,0x00,0xFF,0xC4,0x00,0x1F,0x00,0x00,
        0x01,0x05,0x01,0x01,0x01,0x01,0x01,0x01,0x00,0x00,0x00,0x00,
        0x00,0x00,0x00,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,
        0x09,0x0A,0x0B,0xFF,0xC4,0x00,0xB5,0x10,0x00,0x02,0x01,0x03,
        0x03,0x02,0x04,0x03,0x05,0x05,0x04,0x04,0x00,0x00,0x01,0x7D,
        0x01,0x02,0x03,0x00,0x04,0x11,0x05,0x12,0x21,0x31,0x41,0x06,
        0x13,0x51,0x61,0x07,0x22,0x71,0x14,0x32,0x81,0x91,0xA1,0x08,
        0x23,0x42,0xB1,0xC1,0x15,0x52,0xD1,0xF0,0x24,0x33,0x62,0x72,
        0x82,0x09,0x0A,0x16,0x17,0x18,0x19,0x1A,0x25,0x26,0x27,0x28,
        0x29,0x2A,0x34,0x35,0x36,0x37,0x38,0x39,0x3A,0x43,0x44,0x45,
        0x46,0x47,0x48,0x49,0x4A,0x53,0x54,0x55,0x56,0x57,0x58,0x59,
        0x5A,0x63,0x64,0x65,0x66,0x67,0x68,0x69,0x6A,0x73,0x74,0x75,
        0x76,0x77,0x78,0x79,0x7A,0x83,0x84,0x85,0x86,0x87,0x88,0x89,
        0x8A,0x93,0x94,0x95,0x96,0x97,0x98,0x99,0x9A,0xA2,0xA3,0xA4,
        0xA5,0xA6,0xA7,0xA8,0xA9,0xAA,0xB2,0xB3,0xB4,0xB5,0xB6,0xB7,
        0xB8,0xB9,0xBA,0xC2,0xC3,0xC4,0xC5,0xC6,0xC7,0xC8,0xC9,0xCA,
        0xD2,0xD3,0xD4,0xD5,0xD6,0xD7,0xD8,0xD9,0xDA,0xE1,0xE2,0xE3,
        0xE4,0xE5,0xE6,0xE7,0xE8,0xE9,0xEA,0xF1,0xF2,0xF3,0xF4,0xF5,
        0xF6,0xF7,0xF8,0xF9,0xFA,0xFF,0xDA,0x00,0x08,0x01,0x01,0x00,
        0x00,0x3F,0x00,0xFB,0x28,0x28,0xA2,0x80,0xFF,0xD9
    ])

# ─────────────────────────────────────────────
#  1. HEALTH / ROOT
# ─────────────────────────────────────────────
section("1. HEALTH & ROOT")
r = get("/")
test("Root endpoint alive", r.status_code == 200, r.text[:120])
r = get("/api/health")
test("Health endpoint (/api/health)", r.status_code == 200, r.text[:80])

# ─────────────────────────────────────────────
#  2. CHAT AI  (OpenAI gpt-4o-mini)
# ─────────────────────────────────────────────
section("2. CHAT AI — Natural Language Q&A")
r = post("/api/chat/", {"message": "What is anemia and how to prevent it?", "language": "en", "context": ""})
ok = r.status_code == 200 and "response" in _safe(r)
reply = _safe(r).get("response", r.text)
is_live = ok and "offline" not in reply.lower() and "unavailable" not in reply.lower()
test("Chat: anemia Q&A — endpoint alive", ok, reply[:200])
test("Chat: using live OpenAI (not offline)", is_live, "(fallback: key missing or API error)" if not is_live else "✓ real AI response")

r = post("/api/chat/", {"message": "खून की कमी क्या है?", "language": "hi", "context": ""})
test("Chat: Hindi question", r.status_code == 200 and "response" in _safe(r), _safe(r).get("response","")[:150])

r = get("/api/chat/memory")
test("Chat memory: fetch list", r.status_code == 200, r.text[:80])

# ─────────────────────────────────────────────
#  3. TEXT-TO-SPEECH (TTS)
#  POST /api/voice/speak?text=...  (query param, not body)
# ─────────────────────────────────────────────
section("3. TTS — Text to Speech")
r = post("/api/voice/speak", params={"text": "Namaste! Yeh Sahaayak pranali hai."})
ok = r.status_code == 200
body = _safe(r)
has_audio = bool(body.get("audio_base64", ""))
test("TTS: Hindi text → response", ok, f"engine={body.get('engine')}  audio_b64_len={len(body.get('audio_base64',''))} chars" if ok else r.text[:150])
test("TTS: audio_base64 present", has_audio, body.get("engine","") + " " + body.get("error",""))

r = post("/api/voice/speak", params={"text": "Hello, this is a test of Sahaayak voice system."})
ok = r.status_code == 200
body = _safe(r)
test("TTS: English text → audio_base64", ok and bool(body.get("audio_base64")),
     f"engine={body.get('engine')} len={len(body.get('audio_base64',''))}" if ok else r.text[:150])

# Optionally save decoded audio
if ok and body.get("audio_base64"):
    import base64
    audio_bytes = base64.b64decode(body["audio_base64"])
    Path(r"c:\Users\reetu\Desktop\SahaayakSeva\tts_test.mp3").write_bytes(audio_bytes)
    test("TTS: decoded audio saved to disk", True, f"{len(audio_bytes)} bytes → tts_test.mp3")

# ─────────────────────────────────────────────
#  4. STT — Speech to Text  (field: "file", not "audio")
# ─────────────────────────────────────────────
section("4. STT — Speech to Text (Whisper / VOSK)")
wav_data = make_wav_bytes()
r = post("/api/voice/transcribe",
         files={"file": ("silence.wav", io.BytesIO(wav_data), "audio/wav")})
ok = r.status_code == 200
body = _safe(r)
test("STT: WAV → transcribe endpoint alive", ok, json.dumps(body)[:200] if ok else r.text[:150])
test("STT: returns 'text' field", "text" in body, str(body)[:100])

# ─────────────────────────────────────────────
#  5. VOICE ASK — STT + Chat combined  (field: "file")
# ─────────────────────────────────────────────
section("5. VOICE ASK — Full Voice Pipeline")
r = post("/api/voice/ask",
         files={"file": ("silence.wav", io.BytesIO(wav_data), "audio/wav")})
ok = r.status_code == 200
body = _safe(r)
test("Voice ASK: WAV → full pipeline", ok, str(body)[:200] if ok else r.text[:150])

# ─────────────────────────────────────────────
#  6. TRANSLATION  (fields: source_lang, target_lang)
# ─────────────────────────────────────────────
section("6. TRANSLATION — Multilingual")
r = get("/api/translation/languages")
ok = r.status_code == 200
test("Translation: languages list", ok, r.text[:150])

# Correct field names: source_lang / target_lang  (NOT source_language / target_language)
r = post("/api/translation/", {
    "text": "The child is malnourished and needs immediate care.",
    "source_lang": "en",
    "target_lang": "hi"
})
ok = r.status_code == 200
body = _safe(r)
test("Translation: EN → Hindi (medical)", ok, body.get("translated_text","")[:200] if ok else r.text[:150])

r = post("/api/translation/", {
    "text": "Please take iron and folic acid tablets daily.",
    "source_lang": "en",
    "target_lang": "ta"
})
ok = r.status_code == 200
body = _safe(r)
test("Translation: EN → Tamil (nutrition)", ok, body.get("translated_text","")[:200] if ok else r.text[:150])

r = post("/api/translation/", {
    "text": "बच्चे को रोज आयरन की गोली दें।",
    "source_lang": "hi",
    "target_lang": "te"
})
ok = r.status_code == 200
body = _safe(r)
test("Translation: Hindi → Telugu", ok, body.get("translated_text","")[:200] if ok else r.text[:150])

# ─────────────────────────────────────────────
#  7. OCR — Document Scanning
# ─────────────────────────────────────────────
section("7. OCR — Document Scanning")
jpeg_bytes = make_tiny_jpeg()
r = post("/api/ocr/scan", files={"file": ("health_card.jpg", io.BytesIO(jpeg_bytes), "image/jpeg")})
ok = r.status_code == 200
body = _safe(r)
test("OCR: JPEG scan → success", ok, str(body)[:200] if ok else r.text[:150])
if ok:
    has_fields = "extracted_text" in body or "ai_analysis" in body or "filename" in body
    test("OCR: response has expected fields", has_fields, str(list(body.keys())))

r = get("/api/ocr/documents")
test("OCR: list all scanned documents", r.status_code == 200, r.text[:150])

# ─────────────────────────────────────────────
#  8. NEWS FEED (Serper)
# ─────────────────────────────────────────────
section("8. NEWS FEED (Serper API)")
r = get("/api/news/categories")
test("News: categories list", r.status_code == 200, r.text[:200])

r = get("/api/news/feed", params={"language": "en", "state": "UP", "category": "schemes", "tab": "seva"})
ok = r.status_code == 200
body = _safe(r)
articles = body.get("articles", [])
test("News: live feed (UP / schemes)", ok, f"{len(articles)} articles  | source: {body.get('meta',{}).get('source','?')}")
if articles:
    test("News: article has title", bool(articles[0].get("title")), articles[0].get("title","")[:100])

r = get("/api/news/feed", params={"language": "hi", "state": "Bihar", "category": "welfare", "tab": "news"})
ok = r.status_code == 200
body = _safe(r)
test("News: Hindi feed (Bihar welfare)", ok, f"{len(body.get('articles',[]))} articles")

# Cache is DELETE-only
r = delete("/api/news/cache")
test("News: clear cache (DELETE)", r.status_code in (200, 204), r.text[:80])

# ─────────────────────────────────────────────
#  9. GOVERNMENT SCHEMES (AI + Serper)
# ─────────────────────────────────────────────
section("9. GOVERNMENT SCHEMES (AI + Serper Search)")
r = get("/api/schemes/list")
ok = r.status_code == 200
body = _safe(r)
test("Schemes: list all", ok, str(body)[:200])

r = post("/api/schemes/info", {"query": "PM Matru Vandana maternity benefit", "state": "UP"})
ok = r.status_code == 200
body = _safe(r)
info = body.get("information","")
test("Schemes: PM Matru Vandana AI info", ok, info[:300])
is_live_ai = ok and len(info) > 100 and "offline" not in info.lower()
test("Schemes: returned real content", is_live_ai, "(short / offline)" if not is_live_ai else "✓")

r = post("/api/schemes/info", {"query": "बेटी बचाओ बेटी पढ़ाओ", "state": "Delhi"})
ok = r.status_code == 200
body = _safe(r)
test("Schemes: Hindi query (Beti Bachao)", ok, body.get("information","")[:200])

# ─────────────────────────────────────────────
#  10. NUTRITION (AI) — correct model: category + vegetarian
# ─────────────────────────────────────────────
section("10. NUTRITION ADVICE (AI)")
r = get("/api/nutrition/categories")
test("Nutrition: categories list", r.status_code == 200, r.text[:150])

# NutritionRequest model: category (infant/toddler/pregnant/lactating) + vegetarian
r = post("/api/nutrition/advice", {"category": "infant", "vegetarian": False})
ok = r.status_code == 200
body = _safe(r)
test("Nutrition: infant advice", ok, str(body.get("advice",""))[:300] if ok else r.text[:150])

r = post("/api/nutrition/advice", {"category": "pregnant", "vegetarian": True})
ok = r.status_code == 200
body = _safe(r)
test("Nutrition: pregnant vegetarian advice", ok, str(body.get("advice",""))[:200] if ok else r.text[:150])

r = get("/api/nutrition/quick-guide/pregnant")
test("Nutrition: quick guide (pregnant)", r.status_code == 200, r.text[:200])

r = get("/api/nutrition/quick-guide/infant")
test("Nutrition: quick guide (infant)", r.status_code == 200, r.text[:200])

# ─────────────────────────────────────────────
#  11. MOTHERS — CRUD
# ─────────────────────────────────────────────
section("11. MOTHERS REGISTRY — CRUD")
r = post("/api/mothers/", {
    "name": "Priya Sharma",
    "age": 24,
    "phone": "9876543210",
    "address": "Village Rampur, District Sitapur, UP",
    "due_date": "2026-07-22",
    "risk_level": "normal",
    "health_notes": "First pregnancy, healthy",
    "num_children": 0
})
ok = r.status_code in (200, 201)
body = _safe(r)
mid = body.get("id") if ok else None
test("Mothers: CREATE Priya Sharma", ok, f"id={mid}  {str(body)[:120]}")

r = get("/api/mothers/")
ok = r.status_code == 200
mlist = r.json() if ok else []
test("Mothers: LIST", ok, f"{len(mlist)} mothers")

r = get("/api/mothers/stats/summary")
test("Mothers: stats summary", r.status_code == 200, r.text[:150])

r = get("/api/mothers/alerts/all")
test("Mothers: alerts", r.status_code == 200, r.text[:150])

if mid:
    r = put(f"/api/mothers/{mid}", {
        "name": "Priya Sharma", "age": 24, "phone": "9876543210",
        "address": "Village Rampur, UP", "risk_level": "high",
        "health_notes": "BP elevated", "num_children": 0
    })
    test("Mothers: UPDATE risk→high", r.status_code == 200, r.text[:100])

    r = delete(f"/api/mothers/{mid}")
    test("Mothers: DELETE", r.status_code in (200, 204), r.text[:80])

# ─────────────────────────────────────────────
#  12. CHILDREN — CRUD + Growth  (model fields: weight/height NOT weight_kg/height_cm)
# ─────────────────────────────────────────────
section("12. CHILDREN REGISTRY — CRUD + GROWTH")
r = post("/api/children/", {
    "name": "Arjun Kumar",
    "age_months": 18,
    "weight": 9.2,        # ← correct field name
    "height": 79.5,       # ← correct field name
    "gender": "male",
    "guardian_name": "Sunita Kumar",
    "guardian_phone": "9123456789",
    "notes": "Active child, no allergies"
})
ok = r.status_code in (200, 201)
body = _safe(r)
cid = body.get("id") if ok else None
test("Children: CREATE Arjun (18mo, 9.2kg)", ok, f"id={cid} classification={body.get('classification')}  {str(body)[:120]}")

r = get("/api/children/")
ok = r.status_code == 200
clist = r.json() if ok else []
test("Children: LIST", ok, f"{len(clist)} children")

r = get("/api/children/stats/summary")
test("Children: stats summary", r.status_code == 200, r.text[:150])

# GrowthInput model: weight/height (not weight_kg/height_cm), no language field
r = post("/api/children/assess-growth", {
    "age_months": 18,
    "weight": 9.2,
    "height": 79.5,
    "gender": "male"
})
ok = r.status_code == 200
body = _safe(r)
test("Children: growth assessment", ok, str(body)[:200] if ok else r.text[:150])

if cid:
    r = delete(f"/api/children/{cid}")
    test("Children: DELETE", r.status_code in (200, 204), r.text[:80])

# ─────────────────────────────────────────────
#  13. NOTES + REMINDERS
# ─────────────────────────────────────────────
section("13. NOTES & REMINDERS")
r = post("/api/notes/", {
    "title": "Home visit — Priya Sharma",
    "content": "Visited patient today. BP 130/90. Prescribed rest and iron tablets.",
    "tags": "home-visit,bp,iron"
})
ok = r.status_code in (200, 201)
body = _safe(r)
nid = body.get("id") if ok else None
test("Notes: CREATE field note", ok, f"id={nid}")

r = get("/api/notes/")
test("Notes: LIST", r.status_code == 200, f"{len(r.json()) if r.status_code==200 else '?'} notes")

r = post("/api/notes/reminders", {
    "title": "Follow-up visit Priya",
    "description": "Check BP and weight",
    "due_date": "2026-03-26T10:00:00",
    "category": "health"
})
ok = r.status_code in (200, 201)
body = _safe(r)
rid = body.get("id") if ok else None
test("Reminders: CREATE follow-up", ok, f"id={rid}")

r = get("/api/notes/reminders/all")
test("Reminders: LIST all", r.status_code == 200, r.text[:120])

r = get("/api/notes/reminders/pending")
test("Reminders: pending list", r.status_code == 200, r.text[:120])

if rid:
    r = put(f"/api/notes/reminders/{rid}/complete", {})  # PUT not POST
    test("Reminders: MARK complete (PUT)", r.status_code in (200, 204), r.text[:80])

if nid:
    r = delete(f"/api/notes/{nid}")
    test("Notes: DELETE", r.status_code in (200, 204), r.text[:80])

# ─────────────────────────────────────────────
#  14. REPORTS + VISITS
# ─────────────────────────────────────────────
section("14. FIELD VISIT REPORTS")
r = post("/api/reports/visits", {
    "visit_type": "antenatal",
    "visit_date": "2026-03-12",
    "notes": "BP normal, fetal heart rate 140bpm",
    "worker_name": "Sunita ASHA",
    "location": "Village Rampur"
})
ok = r.status_code in (200, 201)
body = _safe(r)
vid = body.get("id") if ok else None
test("Reports: CREATE antenatal visit", ok, f"id={vid}  {str(body)[:120]}")

r = get("/api/reports/visits")
test("Reports: LIST visits", r.status_code == 200, r.text[:150])

r = get("/api/reports/dashboard/stats")
ok = r.status_code == 200
body = _safe(r)
test("Reports: DASHBOARD stats", ok, str(body)[:250])

r = get("/api/reports/")
test("Reports: LIST all reports", r.status_code == 200, r.text[:150])

# ─────────────────────────────────────────────
#  15. AUDIT LOGS + SYNC
# ─────────────────────────────────────────────
section("15. AUDIT LOGS & OFFLINE SYNC")
r = get("/api/audit-logs")
ok = r.status_code == 200
body = _safe(r)
test("Audit logs: fetch", ok, f"{len(body.get('logs',[]))} entries")

r = post("/api/sync", {"items": []})
test("Offline sync endpoint", r.status_code == 200, r.text[:80])

# ─────────────────────────────────────────────
#  SUMMARY
# ─────────────────────────────────────────────
section("FINAL SUMMARY")
passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)
total  = len(results)

print(f"\n  Total tests : {total}")
print(f"  {PASS} Passed    : {passed}")
print(f"  {FAIL} Failed    : {failed}")
print(f"  Score       : {passed}/{total}  ({round(passed/total*100)}%)\n")

if failed:
    print("  FAILED TESTS:")
    for label, ok in results:
        if not ok:
            print(f"    {FAIL}  {label}")
print()

# Also write concise summary to a file for easy reading
with open("test_summary.txt", "w", encoding="utf-8") as f:
    f.write(f"Total tests : {total}\n")
    f.write(f"Passed      : {passed}\n")
    f.write(f"Failed      : {failed}\n")
    f.write(f"Score       : {passed}/{total}  ({round(passed/total*100)}%)\n")
    if failed:
        f.write("\nFAILED TESTS:\n")
        for label, ok in results:
            if not ok:
                f.write(f"  FAIL  {label}\n")
