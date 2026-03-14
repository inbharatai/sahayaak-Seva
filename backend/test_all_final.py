"""Comprehensive test of all SahaayakSeva API endpoints."""
import json, struct, io, time
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode, quote

BASE = "http://127.0.0.1:8000"
PASS = 0
FAIL = 0
results = []

def test(name, method, path, body=None, content_type="application/json", expect=200, raw=False):
    global PASS, FAIL
    url = BASE + path
    data = None
    headers = {}
    if body and content_type == "application/json":
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    elif body and "multipart" in content_type:
        data = body
        headers["Content-Type"] = content_type
    try:
        req = Request(url, data=data, headers=headers, method=method)
        resp = urlopen(req, timeout=30)
        code = resp.status
        rbody = resp.read()
        if raw:
            result = f"{len(rbody)} bytes"
        else:
            result = json.loads(rbody.decode())
    except HTTPError as e:
        code = e.code
        result = e.read().decode()[:200]
    except Exception as e:
        code = 0
        result = str(e)[:200]
    
    status = "PASS" if code == expect else "FAIL"
    if status == "PASS":
        PASS += 1
    else:
        FAIL += 1
    results.append((status, name, code, result))
    short = str(result)[:120]
    print(f"  {'✅' if status=='PASS' else '❌'} {name}: {code} {short}")
    return result

def make_wav():
    """Minimal valid WAV file (1 second of silence)."""
    sr, dur, ch = 16000, 1, 1
    n = sr * dur * ch
    buf = io.BytesIO()
    buf.write(b"RIFF")
    buf.write(struct.pack("<I", 36 + n * 2))
    buf.write(b"WAVE")
    buf.write(b"fmt ")
    buf.write(struct.pack("<IHHIIHH", 16, 1, ch, sr, sr * ch * 2, ch * 2, 16))
    buf.write(b"data")
    buf.write(struct.pack("<I", n * 2))
    buf.write(b"\x00\x00" * n)
    return buf.getvalue()

def make_bmp():
    """Minimal 2x2 BMP image."""
    w, h = 2, 2
    row = b"\xff\xff\xff" * w + b"\x00" * (w * 3 % 4)
    pixels = row * h
    hdr = struct.pack("<2sIHHI", b"BM", 54 + len(pixels), 0, 0, 54)
    dib = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(pixels), 2835, 2835, 0, 0)
    return hdr + dib + pixels

def multipart(fields=None, files=None):
    boundary = "----Boundary12345"
    body = b""
    if fields:
        for k, v in fields.items():
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
    if files:
        for fname, fdata, ftype in files:
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{fname}\"\r\nContent-Type: {ftype}\r\n\r\n".encode()
            body += fdata + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"

# ============ TESTS ============

print("\n=== 1. HEALTH ===")
test("Root", "GET", "/")
test("Health", "GET", "/api/health")

print("\n=== 2. CHAT (AI) ===")
r = test("Chat English", "POST", "/api/chat/", {"message": "Hello, what can you help me with?"})
if isinstance(r, dict):
    print(f"    AI response: {str(r.get('response',''))[:100]}")
r = test("Chat Hindi", "POST", "/api/chat/", {"message": "मेरा नाम रीतू है, मुझे पोषण के बारे में बताओ"})
if isinstance(r, dict):
    print(f"    AI response: {str(r.get('response',''))[:100]}")

print("\n=== 3. MEMORY ===")
test("Save memory", "POST", "/api/chat/memory", {"key": "worker_name", "value": "Reetu Sharma"})
test("Save memory 2", "POST", "/api/chat/memory", {"key": "district", "value": "Lucknow"})
r = test("List memories", "GET", "/api/chat/memory")
mem_id = None
if isinstance(r, list) and len(r) > 0:
    mem_id = r[0]["id"]
    print(f"    Memories: {[(m['key'],m['value']) for m in r]}")
if mem_id:
    test("Delete memory", "DELETE", f"/api/chat/memory/{mem_id}")

print("\n=== 4. VOICE - TTS ===")
r = test("TTS Hindi", "POST", f"/api/voice/speak?text={quote('नमस्ते, मैं सहायक सेवा हूं')}", raw=True)

print("\n=== 5. VOICE - STT ===")
wav = make_wav()
body, ct = multipart(files=[("test.wav", wav, "audio/wav")])
test("STT", "POST", "/api/voice/transcribe", body=body, content_type=ct)

print("\n=== 6. VOICE - ASK (STT→Chat→TTS) ===")
body, ct = multipart(files=[("test.wav", wav, "audio/wav")])
test("Voice Ask", "POST", "/api/voice/ask", body=body, content_type=ct)

print("\n=== 7. OCR ===")
bmp = make_bmp()
body, ct = multipart(files=[("test.bmp", bmp, "image/bmp")])
test("OCR Scan", "POST", "/api/ocr/scan", body=body, content_type=ct)
r = test("OCR Documents", "GET", "/api/ocr/documents")
if isinstance(r, list) and len(r) > 0:
    doc_id = r[0]["id"]
    test("OCR Get Doc", "GET", f"/api/ocr/documents/{doc_id}")
    test("OCR Download", "GET", f"/api/ocr/documents/{doc_id}/download", raw=True)

print("\n=== 8. TRANSLATION ===")
test("Languages", "GET", "/api/translation/languages")
t1 = test("Translate en→hi", "POST", "/api/translation/", {"text": "Good morning, how are you?", "source_lang": "en", "target_lang": "hi"})
if isinstance(t1, dict):
    print(f"    Hindi: {t1.get('translated_text','')}")
t2 = test("Translate en→ta", "POST", "/api/translation/", {"text": "Good morning, how are you?", "source_lang": "en", "target_lang": "ta"})
if isinstance(t2, dict):
    print(f"    Tamil: {t2.get('translated_text','')}")
t3 = test("Translate en→bn", "POST", "/api/translation/", {"text": "Good morning, how are you?", "source_lang": "en", "target_lang": "bn"})
if isinstance(t3, dict):
    print(f"    Bengali: {t3.get('translated_text','')}")
test("Translate formal", "POST", "/api/translation/", {"text": "Please come to the office", "source_lang": "en", "target_lang": "hi", "quality_mode": "formal"})

print("\n=== 9. NOTES ===")
r = test("Create note", "POST", "/api/notes/", {"title": "Visit Report", "content": "Visited 5 families in Ward 12", "category": "field_visit"})
note_id = r["id"] if isinstance(r, dict) else None
test("List notes", "GET", "/api/notes/")
if note_id:
    test("Get note", "GET", f"/api/notes/{note_id}")
    test("Update note", "PUT", f"/api/notes/{note_id}", {"title": "Visit Report Updated", "content": "Visited 7 families in Ward 12", "category": "field_visit"})
    test("Delete note", "DELETE", f"/api/notes/{note_id}")

print("\n=== 10. REMINDERS ===")
r = test("Create reminder", "POST", "/api/notes/reminders", {"title": "Home visit", "description": "Visit Sunita's family", "due_date": "2026-03-15T10:00:00"})
rem_id = r["id"] if isinstance(r, dict) else None
test("List reminders", "GET", "/api/notes/reminders/all")
test("Pending reminders", "GET", "/api/notes/reminders/pending")
if rem_id:
    test("Complete reminder", "PUT", f"/api/notes/reminders/{rem_id}/complete")
    test("Delete reminder", "DELETE", f"/api/notes/reminders/{rem_id}")

print("\n=== 11. NEWS ===")
test("News categories", "GET", "/api/news/categories")
test("News feed", "GET", "/api/news/feed?category=top")

print("\n=== 12. CHILDREN ===")
r = test("Create child", "POST", "/api/children/", {"name": "Arjun", "age_months": 24, "weight": 10.5, "height": 82, "gender": "male"})
child_id = r["id"] if isinstance(r, dict) else None
if isinstance(r, dict):
    print(f"    Classification: {r.get('classification','')}")
test("List children", "GET", "/api/children/")
test("Children stats", "GET", "/api/children/stats/summary")
test("Growth assessment", "POST", "/api/children/assess-growth", {"age_months": 24, "weight": 10.5, "height": 82, "gender": "male"})
if child_id:
    test("Delete child", "DELETE", f"/api/children/{child_id}")

print("\n=== 13. MOTHERS ===")
r = test("Create mother", "POST", "/api/mothers/", {"name": "Sunita Devi", "age": 25, "phone": "9876543210", "risk_level": "normal", "num_children": 2})
mother_id = r["id"] if isinstance(r, dict) else None
test("List mothers", "GET", "/api/mothers/")
test("Mother alerts", "GET", "/api/mothers/alerts/all")
test("Mother stats", "GET", "/api/mothers/stats/summary")
if mother_id:
    test("Delete mother", "DELETE", f"/api/mothers/{mother_id}")

print("\n=== 14. NUTRITION ===")
test("Nutrition categories", "GET", "/api/nutrition/categories")
test("Nutrition advice (infant)", "POST", "/api/nutrition/advice", {"category": "infant", "vegetarian": True})
test("Nutrition advice (pregnant)", "POST", "/api/nutrition/advice", {"category": "pregnant"})
test("Quick guide", "GET", "/api/nutrition/quick-guide/toddler")

print("\n=== 15. GOVERNMENT SCHEMES ===")
r = test("Scheme list", "GET", "/api/schemes/list")
if isinstance(r, dict) and "schemes" in r:
    print(f"    Schemes: {[s['name'] for s in r['schemes'][:3]]}...")
test("Scheme info (AI)", "POST", "/api/schemes/info", {"scheme_name": "POSHAN Abhiyaan", "query": "eligibility criteria"})
r2 = test("Scheme detail", "GET", "/api/schemes/info/poshan")
if isinstance(r2, dict):
    print(f"    Description: {str(r2.get('description',''))[:100]}")

print("\n=== 16. REPORTS ===")
test("List reports", "GET", "/api/reports/")
test("Dashboard stats", "GET", "/api/reports/dashboard/stats")
r = test("Create visit", "POST", "/api/reports/visits", {"visit_type": "home_visit", "visit_date": "2026-03-12", "notes": "Routine checkup", "worker_name": "Reetu"})
visit_id = r["id"] if isinstance(r, dict) else None
test("List visits", "GET", "/api/reports/visits")
if visit_id:
    test("Delete visit", "DELETE", f"/api/reports/visits/{visit_id}")

print("\n=== 17. AUDIT LOGS ===")
test("Audit logs", "GET", "/api/audit-logs")

print("\n=== 18. SYNC ===")
test("Sync", "POST", "/api/sync", {"queue": []})

# ============ SUMMARY ============
print(f"\n{'='*60}")
print(f"  TOTAL: {PASS + FAIL} tests | ✅ PASS: {PASS} | ❌ FAIL: {FAIL}")
print(f"{'='*60}")
if FAIL > 0:
    print("\n  FAILURES:")
    for status, name, code, result in results:
        if status == "FAIL":
            print(f"    ❌ {name}: got {code}, response: {str(result)[:150]}")
