import urllib.request
import urllib.error

BASE = "http://localhost:8005"
checks = [
    ("GET",  "/api/health",                      None),
    ("GET",  "/",                                 None),
    ("POST", "/api/chat/",                        b'{"message":"Hello"}'),
    ("GET",  "/api/chat/memory",                  None),
    ("POST", "/api/translation/",                 b'{"text":"Hello","target_lang":"hi","source_lang":"en"}'),
    ("GET",  "/api/translation/languages",        None),
    ("GET",  "/api/nutrition/categories",         None),
    ("GET",  "/api/nutrition/quick-guide/infant", None),
    ("POST", "/api/nutrition/advice",             b'{"category":"infant","vegetarian":false,"language":"en"}'),
    ("GET",  "/api/children/",                    None),
    ("GET",  "/api/mothers/",                     None),
    ("GET",  "/api/children/stats/summary",       None),
    ("GET",  "/api/mothers/stats/summary",        None),
    ("GET",  "/api/mothers/alerts/all",           None),
    ("GET",  "/api/patients/",                    None),
    ("GET",  "/api/reports/",                     None),
    ("GET",  "/api/reports/visits",               None),
    ("GET",  "/api/reports/dashboard/stats",      None),
    ("GET",  "/api/notes/",                       None),
    ("GET",  "/api/notes/reminders/all",          None),
    ("GET",  "/api/notes/reminders/pending",      None),
    ("GET",  "/api/ocr/documents",                None),
    ("GET",  "/api/tasks/",                       None),
    ("GET",  "/api/calendar/events",              None),
    ("GET",  "/api/field-survey/",                None),
    ("GET",  "/api/schemes/list",                 None),
    ("POST", "/api/schemes/info",                 b'{"query":"PMJAY","language":"en"}'),
    ("GET",  "/api/news/feed",                    None),
    ("GET",  "/api/news/categories",              None),
    ("GET",  "/api/audit-logs",                   None),
    ("GET",  "/api/email/inbox",                None),
    ("GET",  "/api/push/vapid-public-key",        None),
    ("GET",  "/api/alerts/pending",               None),
]

passed = 0
failed = 0
failures = []

print("=" * 58)
print(f"  LIVE ENDPOINT SWEEP  —  {len(checks)} routes")
print("=" * 58)

for method, path, body in checks:
    try:
        headers = {"Content-Type": "application/json"} if body else {}
        req = urllib.request.Request(
            BASE + path, data=body, method=method, headers=headers
        )
        with urllib.request.urlopen(req, timeout=12) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception:
        code = 0

    ok = 200 <= code < 300
    sym = "PASS" if ok else "FAIL"
    if ok:
        passed += 1
    else:
        failed += 1
        failures.append(f"{method} {path} → {code}")
    print(f"  {sym}  [{code:>3}]  {method:<4}  {path}")

print("-" * 58)
print(f"  PASSED: {passed}   FAILED: {failed}   TOTAL: {len(checks)}")
print("=" * 58)
if failures:
    print("\n  FAILURES:")
    for f in failures:
        print(f"    {f}")
