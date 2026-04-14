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
        if 'respondent_name_invalid_or_non_english' in expected_issues:
            assert 'survey_contains_non_english_script' in result['validation_issues'], case['id']
