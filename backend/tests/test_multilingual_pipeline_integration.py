import json
from pathlib import Path

from utils.ai import extract_from_transcript

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "multilingual_pipeline_cases.json"
CASES = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


class _FakeMessage:
    def __init__(self, content: str):
        self.content = content


class _FakeChoice:
    def __init__(self, content: str):
        self.message = _FakeMessage(content)


class _FakeResponse:
    def __init__(self, content: str):
        self.choices = [_FakeChoice(content)]


class _FakeCompletions:
    def __init__(self, content: str):
        self._content = content

    def create(self, **kwargs):
        return _FakeResponse(self._content)


class _FakeChat:
    def __init__(self, content: str):
        self.completions = _FakeCompletions(content)


class _FakeClient:
    def __init__(self, content: str):
        self.chat = _FakeChat(content)


def test_multilingual_pipeline_cases(monkeypatch):
    for case in CASES:
        monkeypatch.setattr('utils.ai.get_client', lambda content=json.dumps(case['model_response'], ensure_ascii=False): _FakeClient(content))
        result = extract_from_transcript(case['transcript'], case['mode'])

        assert result['success'] is True, case['id']
        assert result['confidence'] == case['expected_confidence'], case['id']

        extracted = result['extracted_data']
        for key, expected in case['expected'].items():
            if key == 'medication_name':
                assert extracted['medications'][0]['name'] == expected, case['id']
            else:
                assert extracted[key] == expected, case['id']

        expected_issues = case.get('expected_issues', [])
        if expected_issues:
            assert result['validation_issues'], case['id']
            for issue in expected_issues:
                assert issue in result['validation_issues'], case['id']


def test_extract_from_transcript_falls_back_to_groq_when_openai_fails(monkeypatch):
    class _QuotaClient:
        class _Chat:
            class _Completions:
                def create(self, **kwargs):
                    raise Exception("Error code: 429 - insufficient_quota")

            completions = _Completions()

        chat = _Chat()

    groq_response = {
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
        "patient_illness": "diabetes and hypertension",
        "eye_test": "Y",
        "bp_reading": "140/90",
        "sugar_test": "180",
        "proposed_visit_date": "2026-04-20",
    }

    monkeypatch.setattr('utils.ai.get_client', lambda: _QuotaClient())
    monkeypatch.setattr('utils.ai.get_groq_client', lambda: _FakeClient(json.dumps(groq_response)))

    result = extract_from_transcript(CASES[0]['transcript'], 'patient_form')

    assert result['success'] is True
    assert result['extracted_data']['patient_name'] == 'Rajesh Kumar'
    assert 'fallback_used:openai' in result['validation_issues']
    assert result['requires_review'] is True


def test_extract_from_transcript_falls_back_to_groq_when_openai_returns_invalid_json(monkeypatch):
    groq_response = {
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
        "patient_illness": "diabetes and hypertension",
        "eye_test": "Y",
        "bp_reading": "140/90",
        "sugar_test": "180",
        "proposed_visit_date": "2026-04-20",
    }

    monkeypatch.setattr('utils.ai.get_client', lambda: _FakeClient('{not valid json'))
    monkeypatch.setattr('utils.ai.get_groq_client', lambda: _FakeClient(json.dumps(groq_response)))

    result = extract_from_transcript(CASES[0]['transcript'], 'patient_form')

    assert result['success'] is True
    assert result['extracted_data']['patient_name'] == 'Rajesh Kumar'
    assert 'fallback_used:openai' in result['validation_issues']
    assert 'invalid_json_from_model' not in result['validation_issues']
    assert result['requires_review'] is True
