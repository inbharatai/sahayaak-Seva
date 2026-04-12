"""
Accuracy test for AI-powered patient form auto-fill.

Simulates 10 realistic transcripts a field worker would speak
(English, Hindi, Bengali, mixed) and scores field extraction accuracy.
Marked 'slow' because they call the real OpenAI API.
"""
import os
import pytest
from utils.ai import extract_from_transcript


def _require_api_key():
    """Skip the test if no OpenAI API key is configured."""
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set — skipping live AI accuracy test")



# ── Test cases: (transcript, expected_fields_dict) ────────────────────────
CASES = [
    # 1. Clean English
    {
        "id": "en_clean",
        "transcript": (
            "My name is Priya Sharma, I'm from Anand Nagar branch. "
            "I visited household number 42 in Rampur village. "
            "The patient's name is Rajesh Kumar, male, 45 years old. "
            "Mobile number is 9876543210. He was present. "
            "He is under RHCF treatment. Yes, he is aware of RHCF. "
            "He has diabetes and hypertension. "
            "Eye test done. BP reading 140 over 90. Sugar test 180 mg/dL. "
            "Proposed next visit on 2026-04-20."
        ),
        "expected": {
            "rha_name": "Priya Sharma",
            "branch_name": "Anand Nagar",
            "village_name": "Rampur",
            "household_number": "42",
            "patient_name": "Rajesh Kumar",
            "patient_gender": "Male",
            "patient_age": "45",
            "patient_mobile_number": "9876543210",
            "present_absent": "Present",
            "under_treatment": "RHCF",
            "aware_of_rhcf": "Y",
            "eye_test": "Y",
            "bp_reading": "140/90",
            "sugar_test": "180",
            "proposed_visit_date": "2026-04-20",
        },
    },

    # 2. Hindi transcript
    {
        "id": "hi_natural",
        "transcript": (
            "मेरा नाम सुनीता देवी है, मैं गोपालपुर शाखा से हूँ। "
            "गाँव का नाम बेलपुर है, घर नंबर पंद्रह। "
            "मरीज़ का नाम रामलाल यादव है, पुरुष, उम्र साठ साल। "
            "मोबाइल नंबर नौ आठ सात छह पाँच चार तीन दो एक शून्य। "
            "मरीज़ उपस्थित है। आरएचसीएफ के अंतर्गत इलाज हो रहा है। "
            "हाँ, उन्हें RHCF के बारे में पता है। "
            "बीमारी: घुटने का दर्द और बुखार। "
            "आँख की जाँच नहीं हुई। बीपी एक सौ बीस स्लैश अस्सी। "
            "शुगर टेस्ट एक सौ दस। अगली मुलाकात अगले सोमवार।"
        ),
        "expected": {
            "rha_name": "Sunita Devi",
            "branch_name": "Gopalpur",
            "village_name": "Belpur",
            "household_number": "15",
            "patient_name": "Ramlal Yadav",
            "patient_gender": "Male",
            "patient_age": "60",
            "present_absent": "Present",
            "under_treatment": "RHCF",
            "aware_of_rhcf": "Y",
            "eye_test": "N",
            "bp_reading": "120/80",
            "sugar_test": "110",
        },
    },

    # 3. Bengali transcript
    {
        "id": "bn_natural",
        "transcript": (
            "আমার নাম মিতালি দাস। আমি সুন্দরবন শাখায় কাজ করি। "
            "আমি রামনগর গ্রামের বারো নম্বর বাড়িতে গিয়েছিলাম। "
            "রোগীর নাম কমলা বেগম, মহিলা, বয়স পঁয়ত্রিশ বছর। "
            "মোবাইল নম্বর ৯৮৭৬১২৩৪৫০। রোগী উপস্থিত ছিলেন। "
            "তিনি RHCF-এ চিকিৎসা নিচ্ছেন। হ্যাঁ, তিনি RHCF সম্পর্কে জানেন। "
            "অসুস্থতা: জ্বর এবং কাশি। চোখের পরীক্ষা করা হয়েছে। "
            "রক্তচাপ একশো ত্রিশ স্ল্যাশ আশি। চিনির পরীক্ষা নব্বই। "
            "পরবর্তী পরিদর্শন ২০২৬-০৪-২৫।"
        ),
        "expected": {
            "rha_name": "Mitali Das",
            "branch_name": "Sundarban",
            "village_name": "Ramnagar",
            "household_number": "12",
            "patient_name": "Kamala Begum",
            "patient_gender": "Female",
            "patient_age": "35",
            "present_absent": "Present",
            "under_treatment": "RHCF",
            "aware_of_rhcf": "Y",
            "eye_test": "Y",
            "bp_reading": "130/80",
            "sugar_test": "90",
            "proposed_visit_date": "2026-04-25",
        },
    },

    # 4. Patient absent
    {
        "id": "en_absent",
        "transcript": (
            "This is Asha Verma from Nehru Nagar branch. "
            "Visited house 7, Lalpur village. Patient is Mohan Singh, male, 55. "
            "Patient was absent during the visit. "
            "He is not under any treatment, not aware of RHCF. "
            "Eye test not done. No BP or sugar reading taken. "
            "Will revisit on 2026-04-18."
        ),
        "expected": {
            "rha_name": "Asha Verma",
            "branch_name": "Nehru Nagar",
            "village_name": "Lalpur",
            "household_number": "7",
            "patient_name": "Mohan Singh",
            "patient_gender": "Male",
            "patient_age": "55",
            "present_absent": "Absent",
            "under_treatment": "No",
            "aware_of_rhcf": "N",
            "eye_test": "N",
            "proposed_visit_date": "2026-04-18",
        },
    },

    # 5. Mixed Hindi-English (code-switch)
    {
        "id": "hinglish",
        "transcript": (
            "Mera naam Deepa Singh hai, main Chandpur branch se hoon. "
            "Maine ghar number twenty-two, Meera Nagar mein visit kiya. "
            "Mareez ka naam Fatima Bibi hai, female, age twenty-eight. "
            "Mobile nine eight seven six zero one two three four five. "
            "Mareez present thi. Woh others treatment le rahi hain, "
            "RHCF ke baare mein pata nahi unhe. "
            "Bimari: anemia aur pet dard. Eye test nahi hua. "
            "BP one-ten over seventy. Sugar ninety-five. Next visit 2026-04-22."
        ),
        "expected": {
            "rha_name": "Deepa Singh",
            "branch_name": "Chandpur",
            "village_name": "Meera Nagar",
            "household_number": "22",
            "patient_name": "Fatima Bibi",
            "patient_gender": "Female",
            "patient_age": "28",
            "present_absent": "Present",
            "under_treatment": "Others",
            "aware_of_rhcf": "N",
            "eye_test": "N",
            "bp_reading": "110/70",
            "sugar_test": "95",
            "proposed_visit_date": "2026-04-22",
        },
    },

    # 6. Elderly patient, spoken numbers in English words
    {
        "id": "en_elderly",
        "transcript": (
            "Worker: Kavita Rani, branch: Shivaji Nagar. "
            "House forty, Devpur village. "
            "Patient: Dhanpat Lal, male, seventy-two years. "
            "Patient present. Under RHCF treatment, knows RHCF. "
            "Complaints: chest pain, breathlessness. "
            "Eye test done. BP one-fifty over hundred. Sugar two-twenty. "
            "Next visit 2026-05-01."
        ),
        "expected": {
            "rha_name": "Kavita Rani",
            "branch_name": "Shivaji Nagar",
            "village_name": "Devpur",
            "household_number": "40",
            "patient_name": "Dhanpat Lal",
            "patient_gender": "Male",
            "patient_age": "72",
            "present_absent": "Present",
            "under_treatment": "RHCF",
            "aware_of_rhcf": "Y",
            "eye_test": "Y",
            "bp_reading": "150/100",
            "sugar_test": "220",
            "proposed_visit_date": "2026-05-01",
        },
    },

    # 7. Female patient, other treatment
    {
        "id": "en_female_other_treatment",
        "transcript": (
            "I am Rekha Kumari from Gomti branch. "
            "Visited household five in Sahapur. Patient name Sunita Devi, female, 30. "
            "She was present. She's under treatment at a private hospital, not RHCF. "
            "She doesn't know about RHCF. Illness: anaemia. "
            "Eye test done. No BP recorded. Sugar 85. Next visit 2026-04-19."
        ),
        "expected": {
            "rha_name": "Rekha Kumari",
            "branch_name": "Gomti",
            "village_name": "Sahapur",
            "household_number": "5",
            "patient_name": "Sunita Devi",
            "patient_gender": "Female",
            "patient_age": "30",
            "present_absent": "Present",
            "under_treatment": "Others",
            "aware_of_rhcf": "N",
            "eye_test": "Y",
            "sugar_test": "85",
            "proposed_visit_date": "2026-04-19",
        },
    },

    # 8. Bengali with Devanagari numerals
    {
        "id": "bn_devanagari_nums",
        "transcript": (
            "আমার নাম পূজা মণ্ডল। শাখা: মালদা। "
            "গ্রাম: হরিপুর, ঘর নম্বর ২০। "
            "রোগী: সুরেশ চন্দ্র, পুরুষ, বয়স ৪৮। "
            "মোবাইল: ৯৮৭৬৫৪৩২১০। রোগী অনুপস্থিত। "
            "চিকিৎসা চলছে না। RHCF সম্পর্কে জানেন না। "
            "চোখের পরীক্ষা হয়নি। পরবর্তী পরিদর্শন ২০২৬-০৪-২১।"
        ),
        "expected": {
            "rha_name": "Puja Mandal",
            "branch_name": "Malda",
            "village_name": "Haripur",
            "household_number": "20",
            "patient_name": "Suresh Chandra",
            "patient_gender": "Male",
            "patient_age": "48",
            "patient_mobile_number": "9876543210",
            "present_absent": "Absent",
            "under_treatment": "No",
            "aware_of_rhcf": "N",
            "eye_test": "N",
            "proposed_visit_date": "2026-04-21",
        },
    },

    # 9. Minimal info (only essentials spoken)
    {
        "id": "en_minimal",
        "transcript": (
            "Meena Gupta, Varanasi branch, house 3, Sultanpur. "
            "Patient Ravi Shankar, male, 50, present, RHCF treatment, aware. "
            "No complaints. Eye test done. BP 120/80."
        ),
        "expected": {
            "rha_name": "Meena Gupta",
            "branch_name": "Varanasi",
            "village_name": "Sultanpur",
            "household_number": "3",
            "patient_name": "Ravi Shankar",
            "patient_gender": "Male",
            "patient_age": "50",
            "present_absent": "Present",
            "under_treatment": "RHCF",
            "aware_of_rhcf": "Y",
            "eye_test": "Y",
            "bp_reading": "120/80",
        },
    },

    # 10. Mixed Bengali-English, child patient
    {
        "id": "bn_en_child",
        "transcript": (
            "I am Sumitra Roy from Kolkata North branch. "
            "Household number তিন, Barasat village. "
            "রোগীর নাম Arjun Das, male, বয়স আট বছর। Present. "
            "No treatment. RHCF সম্পর্কে জানে না। "
            "Illness: fever and cold. Eye test নেই। "
            "BP নেওয়া হয়নি। Sugar নেওয়া হয়নি। Next visit 2026-04-24."
        ),
        "expected": {
            "rha_name": "Sumitra Roy",
            "branch_name": "Kolkata North",
            "village_name": "Barasat",
            "household_number": "3",
            "patient_name": "Arjun Das",
            "patient_gender": "Male",
            "patient_age": "8",
            "present_absent": "Present",
            "under_treatment": "No",
            "aware_of_rhcf": "N",
            "eye_test": "N",
            "proposed_visit_date": "2026-04-24",
        },
    },
]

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
    """Runs all 10 cases and asserts overall accuracy ≥ 85%."""
    _require_api_key()
    total_correct = 0
    total_fields = 0
    case_scores = []

    for case in CASES:
        result = extract_from_transcript(case["transcript"], "patient_form")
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
        bar = "█" * int(c / t * 20)
        print(f"  {cid:<30} {c:>2}/{t:<2}  {c/t*100:5.0f}%  {bar}")
    print("-" * 60)
    print(f"  {'TOTAL':<30} {total_correct:>2}/{total_fields:<2}  {overall_pct:5.0f}%")
    print("=" * 60)

    assert overall_pct >= 85, f"Overall accuracy {overall_pct:.1f}% is below 85% threshold"
