"""
Sahaayak Seva core live validation.
Focuses on health, transcribe/voice extraction, patients, prescriptions, media, and reports.
Intentionally excludes news, schemes, and Serper-backed flows.
"""
import io
import json
import os
import wave

import requests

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

        def json(self):
            return {}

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


def make_wav_bytes():
    sample_rate = 16000
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * sample_rate)
    return buf.getvalue()


def make_tiny_jpeg():
    return bytes([
        0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46, 0x00, 0x01,
        0x01, 0x00, 0x00, 0x01, 0x00, 0x01, 0x00, 0x00, 0xFF, 0xDB, 0x00, 0x43,
        0x00, 0x08, 0x06, 0x06, 0x07, 0x06, 0x05, 0x08, 0x07, 0x07, 0x07, 0x09,
        0x09, 0x08, 0x0A, 0x0C, 0x14, 0x0D, 0x0C, 0x0B, 0x0B, 0x0C, 0x19, 0x12,
        0x13, 0x0F, 0x14, 0x1D, 0x1A, 0x1F, 0x1E, 0x1D, 0x1A, 0x1C, 0x1C, 0x20,
        0x24, 0x2E, 0x27, 0x20, 0x22, 0x2C, 0x23, 0x1C, 0x1C, 0x28, 0x37, 0x29,
        0x2C, 0x30, 0x31, 0x34, 0x34, 0x34, 0x1F, 0x27, 0x39, 0x3D, 0x38, 0x32,
        0x3C, 0x2E, 0x33, 0x34, 0x32, 0xFF, 0xC0, 0x00, 0x0B, 0x08, 0x00, 0x01,
        0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0xFF, 0xC4, 0x00, 0x1F, 0x00, 0x00,
        0x01, 0x05, 0x01, 0x01, 0x01, 0x01, 0x01, 0x01, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08,
        0x09, 0x0A, 0x0B, 0xFF, 0xC4, 0x00, 0xB5, 0x10, 0x00, 0x02, 0x01, 0x03,
        0x03, 0x02, 0x04, 0x03, 0x05, 0x05, 0x04, 0x04, 0x00, 0x00, 0x01, 0x7D,
        0x01, 0x02, 0x03, 0x00, 0x04, 0x11, 0x05, 0x12, 0x21, 0x31, 0x41, 0x06,
        0x13, 0x51, 0x61, 0x07, 0x22, 0x71, 0x14, 0x32, 0x81, 0x91, 0xA1, 0x08,
        0x23, 0x42, 0xB1, 0xC1, 0x15, 0x52, 0xD1, 0xF0, 0x24, 0x33, 0x62, 0x72,
        0x82, 0x09, 0x0A, 0x16, 0x17, 0x18, 0x19, 0x1A, 0x25, 0x26, 0x27, 0x28,
        0x29, 0x2A, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x43, 0x44, 0x45,
        0x46, 0x47, 0x48, 0x49, 0x4A, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59,
        0x5A, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6A, 0x73, 0x74, 0x75,
        0x76, 0x77, 0x78, 0x79, 0x7A, 0x83, 0x84, 0x85, 0x86, 0x87, 0x88, 0x89,
        0x8A, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9A, 0xA2, 0xA3, 0xA4,
        0xA5, 0xA6, 0xA7, 0xA8, 0xA9, 0xAA, 0xB2, 0xB3, 0xB4, 0xB5, 0xB6, 0xB7,
        0xB8, 0xB9, 0xBA, 0xC2, 0xC3, 0xC4, 0xC5, 0xC6, 0xC7, 0xC8, 0xC9, 0xCA,
        0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xD9, 0xDA, 0xE1, 0xE2, 0xE3,
        0xE4, 0xE5, 0xE6, 0xE7, 0xE8, 0xE9, 0xEA, 0xF1, 0xF2, 0xF3, 0xF4, 0xF5,
        0xF6, 0xF7, 0xF8, 0xF9, 0xFA, 0xFF, 0xDA, 0x00, 0x08, 0x01, 0x01, 0x00,
        0x00, 0x3F, 0x00, 0xFB, 0x28, 0x28, 0xA2, 0x80, 0xFF, 0xD9,
    ])


PATIENT_FORM_TRANSCRIPT = (
    "My name is Priya Sharma, I'm from Anand Nagar branch. I visited household number 42 in "
    "Rampur village. The patient's name is Rajesh Kumar, male, 45 years old. Mobile number is "
    "9876543210. He was present. He is under RHCF treatment. Yes, he is aware of RHCF. "
    "He has diabetes and hypertension. Eye test done. BP reading 140 over 90. Sugar test 180 mg/dL. "
    "Proposed next visit on 2026-04-20."
)

PRESCRIPTION_TRANSCRIPT = (
    "Patient Rajesh Kumar, male, 45 years old, has fever and cough. Please give Paracetamol 500 mg "
    "twice daily after food for five days and Amoxicillin 250 mg three times daily for five days. "
    "Follow up in three days."
)


def _cleanup_document(doc_id):
    if doc_id:
        delete(f"/api/ocr/documents/{doc_id}")


section("1. HEALTH & ROOT")
r = get("/")
test("Root endpoint alive", r.status_code == 200, r.text[:120])
r = get("/api/health")
test("Health endpoint (/api/health)", r.status_code == 200, r.text[:80])


section("2. TRANSCRIBE & VOICE")
wav_data = make_wav_bytes()
r = post("/api/voice/transcribe", files={"file": ("silence.wav", io.BytesIO(wav_data), "audio/wav")})
body = _safe(r)
test("STT: WAV → transcribe endpoint alive", r.status_code == 200, json.dumps(body)[:200] if r.status_code == 200 else r.text[:150])
test("STT: returns 'text' field", r.status_code == 200 and "text" in body, str(body)[:120])

r = post("/api/voice/ask", files={"file": ("silence.wav", io.BytesIO(wav_data), "audio/wav")})
test("Voice ASK: WAV → full pipeline", r.status_code == 200, r.text[:180])


section("3. VOICE EXTRACTION")
r = post("/api/voice/extract", {"transcript": PATIENT_FORM_TRANSCRIPT, "mode": "patient_form"})
body = _safe(r)
patient_form = body.get("extracted_data", {}) if r.status_code == 200 else {}
test("Voice extract: patient form endpoint alive", r.status_code == 200, body.get("error", r.text[:180]))
test(
    "Voice extract: patient form payload returned",
    r.status_code == 200 and isinstance(patient_form, dict) and (bool(patient_form.get("patient_name")) or body.get("requires_review") is True),
    body.get("error", str(patient_form)[:180]),
)

r = post("/api/voice/extract", {"transcript": PRESCRIPTION_TRANSCRIPT, "mode": "prescription"})
body = _safe(r)
prescription = body.get("extracted_data", {}) if r.status_code == 200 else {}
test("Voice extract: prescription endpoint alive", r.status_code == 200, body.get("error", r.text[:180]))
test(
    "Voice extract: prescription payload returned",
    r.status_code == 200 and isinstance(prescription, dict) and (bool(prescription.get("medications")) or body.get("requires_review") is True),
    body.get("error", str(prescription)[:180]),
)


section("4. PATIENTS, PRESCRIPTIONS & MEDIA")
child_payload = {
    "type": "child",
    "name": "Core Workflow Child",
    "age": 2,
    "age_months": 24,
    "gender": "male",
    "weight": 10.5,
    "height": 82.0,
    "guardian_name": "Parent Name",
    "guardian_phone": "9876543210",
    "notes": "core workflow validation",
}

r = post("/api/patients/", child_payload)
body = _safe(r)
patient_id = body.get("id") if r.status_code in (200, 201) else None
test("Patients: CREATE child beneficiary", r.status_code in (200, 201), f"id={patient_id} {str(body)[:140]}")

r = get("/api/patients/", params={"type": "child"})
test("Patients: LIST child beneficiaries", r.status_code == 200, f"{len(r.json()) if r.status_code == 200 else '?'} children")

r = get("/api/patients/stats/summary")
test("Patients: stats summary", r.status_code == 200, r.text[:150])

r = post("/api/patients/assess-growth", {"age_months": 24, "weight": 10.5, "height": 82.0, "gender": "male"})
test("Patients: growth assessment", r.status_code == 200, r.text[:180])

prescription_id = None
document_media_id = None
xray_media_id = None

if patient_id:
    r = post(
        f"/api/patients/{patient_id}/prescriptions",
        {"patient_id": patient_id, "draft_json": json.dumps({"medications": [{"name": "Paracetamol", "dosage": "500mg"}]})},
    )
    body = _safe(r)
    prescription_id = body.get("id") if r.status_code in (200, 201) else None
    test("Prescriptions: CREATE draft", r.status_code in (200, 201), f"id={prescription_id} {str(body)[:140]}")

    r = get(f"/api/patients/{patient_id}/prescriptions")
    test("Prescriptions: LIST patient drafts", r.status_code == 200, r.text[:150])

    if prescription_id:
        r = put(
            f"/api/patients/prescriptions/{prescription_id}/verify",
            {"doctor_name": "Dr. Core Review", "doctor_registration": "REG-4201"},
        )
        test("Prescriptions: VERIFY draft", r.status_code == 200, r.text[:150])

    jpeg_bytes = make_tiny_jpeg()
    r = post(
        f"/api/patients/{patient_id}/media",
        files={"file": ("report.jpg", io.BytesIO(jpeg_bytes), "image/jpeg")},
        data={"media_kind": "document", "source_type": "camera", "worker_note": "Core workflow upload"},
    )
    body = _safe(r)
    document_media_id = body.get("id") if r.status_code == 200 else None
    test("Patient media: UPLOAD document", r.status_code == 200, f"id={document_media_id} {str(body)[:140]}")

    r = get(f"/api/patients/{patient_id}/media")
    media_list = r.json() if r.status_code == 200 else []
    test("Patient media: LIST vault items", r.status_code == 200, f"{len(media_list)} files")

    r = post(
        f"/api/patients/{patient_id}/media",
        files={"file": ("xray.jpg", io.BytesIO(jpeg_bytes), "image/jpeg")},
        data={"media_kind": "xray", "worker_note": "Follow-up imaging"},
    )
    body = _safe(r)
    xray_media_id = body.get("id") if r.status_code == 200 else None
    test("Patient media: X-ray requires doctor review", r.status_code == 200 and body.get("review_status") == "pending_review", str(body)[:180])

    if xray_media_id:
        r = put(
            f"/api/patients/media/{xray_media_id}/review",
            {
                "doctor_name": "Dr. Core Review",
                "doctor_registration": "REG-4201",
                "doctor_notes": "Reviewed for validation workflow.",
            },
        )
        test("Patient media: MARK reviewed", r.status_code == 200 and _safe(r).get("review_status") == "reviewed", r.text[:180])

for doc_id in (document_media_id, xray_media_id):
    _cleanup_document(doc_id)

if patient_id:
    r = delete(f"/api/patients/{patient_id}")
    test("Patients: DELETE child beneficiary", r.status_code in (200, 204), r.text[:100])


section("5. REPORTS")
r = post(
    "/api/reports/visits",
    {
        "visit_type": "antenatal",
        "visit_date": "2026-03-12",
        "notes": "BP normal, fetal heart rate 140bpm",
        "worker_name": "Sunita ASHA",
        "location": "Village Rampur",
    },
)
body = _safe(r)
visit_id = body.get("id") if r.status_code in (200, 201) else None
test("Reports: CREATE field visit", r.status_code in (200, 201), f"id={visit_id} {str(body)[:140]}")

r = get("/api/reports/visits")
test("Reports: LIST visits", r.status_code == 200, r.text[:150])

r = get("/api/reports/dashboard/stats")
test("Reports: DASHBOARD stats", r.status_code == 200, r.text[:180])

r = get("/api/reports/")
test("Reports: LIST all reports", r.status_code == 200, r.text[:150])


section("FINAL SUMMARY")
passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)
total = len(results)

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
