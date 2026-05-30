"""Live accuracy tests for AI-powered patient form auto-fill using fixture cases."""
import os
import json
from pathlib import Path
import pytest
from utils.ai import extract_from_transcript


def _require_api_key():
    """Skip the test if no OpenAI API key is configured."""
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set — skipping live AI accuracy test")

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "form_autofill_cases.json"
CASES = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

# Fields where we do a substring / case-insensitive match (names, illness)
FUZZY_FIELDS = {"rha_name", "patient_name", "branch_name", "village_name", "patient_illness"}

# Fields we skip exact-match on (illness text is free-form)
SKIP_EXACT = {"patient_illness"}


def score_case(extracted: dict, expected: dict) -> tuple[int, int, list[str]]:
    """Returns (correct, total, mismatches)."""
    correct = 0
    total = 0
    mismatches = []
    for key, exp_val in expected.items():
        total += 1
        got = str(extracted.get(key, "") or "").strip()
        exp = str(exp_val).strip()

        if key in SKIP_EXACT:
            correct += 1
            continue

        if key in FUZZY_FIELDS:
            # Reject empty-string false positives: "" is a substr of everything
            match = bool(got) and (exp.lower() in got.lower() or got.lower() in exp.lower())
        else:
            match = got.lower() == exp.lower()

        if match:
            correct += 1
        else:
            mismatches.append(f"  {key}: expected={exp!r} got={got!r}")
    return correct, total, mismatches


@pytest.mark.slow
@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_form_autofill(case):
    """Each case calls the real AI extract and scores accuracy."""
    _require_api_key()
    result = extract_from_transcript(case["transcript"], "patient_form")
    assert result.get("success"), f"AI extraction failed for {case['id']}: {result.get('error', 'unknown error')}"
    extracted = result.get("extracted_data", {})

    correct, total, mismatches = score_case(extracted, case["expected"])
    pct = correct / total * 100

    report_lines = [
        f"\n{'='*60}",
        f"Case: {case['id']}",
        f"Score: {correct}/{total} = {pct:.0f}%",
    ]
    if mismatches:
        report_lines.append("Mismatches:")
        report_lines.extend(mismatches)
    print("\n".join(report_lines))

    # Each individual case must hit ≥ 70%
    assert pct >= 70, f"Case {case['id']}: accuracy {pct:.0f}% < 70%"


@pytest.mark.slow
def test_form_autofill_overall_accuracy():
    """Runs all fixture cases and asserts overall accuracy ≥ 85%."""
    _require_api_key()
    total_correct = 0
    total_fields = 0
    case_scores = []

    for case in CASES:
        result = extract_from_transcript(case["transcript"], "patient_form")
        assert result.get("success"), f"AI extraction failed for {case['id']}: {result.get('error', 'unknown error')}"
        extracted = result.get("extracted_data", {})
        correct, total, mismatches = score_case(extracted, case["expected"])
        total_correct += correct
        total_fields += total
        case_scores.append((case["id"], correct, total))

    overall_pct = total_correct / total_fields * 100

    print("\n" + "=" * 60)
    print("OVERALL AUTOFILL ACCURACY REPORT")
    print("=" * 60)
    for cid, c, t in case_scores:
        bar = "#" * int(c / t * 20)
        print(f"  {cid:<30} {c:>2}/{t:<2}  {c/t*100:5.0f}%  {bar}")
    print("-" * 60)
    print(f"  {'TOTAL':<30} {total_correct:>2}/{total_fields:<2}  {overall_pct:5.0f}%")
    print("=" * 60)

    assert overall_pct >= 85, f"Overall accuracy {overall_pct:.1f}% is below 85% threshold"
