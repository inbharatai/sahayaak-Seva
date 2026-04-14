# Voice Pipeline Notes

## Current contract

The voice pipeline now preserves multiple transcript stages instead of collapsing everything into one string.

- `raw_text` or `raw_transcript`: provider output before local cleanup
- `normalized_text` or `normalized_transcript`: after local post-processing and hallucination filtering
- `text` or `transcript`: final text returned to the workflow after optional English translation
- `warnings`: machine-readable review signals such as `language_mismatch`, `translation_unavailable`, or `hallucination_filtered`
- `requires_review`: true when the workflow should not trust the result without user review
- `trace_id`: per-request identifier for correlating transcription and extraction logs

## STT prompt policy

Speech-to-text prompts must remain compact enough for provider limits. The prompt builder in [backend/routers/voice.py](../backend/routers/voice.py) uses short workflow-specific vocabulary hints instead of reusing the long extraction prompts.

Rules:

- Keep prompts under the provider-safe budget
- Preserve anti-hallucination instructions
- Include workflow vocabulary only as guidance
- Never let context hints become long free-form prompts

## Extraction safety

`extract_from_transcript()` in [backend/utils/ai.py](../backend/utils/ai.py) now applies deterministic post-validation for:

- `patient_form`
- `survey`
- `feedback`
- `prescription`

Each extraction result may return:

- `validation_issues`: machine-readable field or schema problems
- `requires_review`: true when the frontend should block unsafe autofill or warn before continuing
- `confidence`: derived from validation issues instead of always returning high

## Frontend behavior

The following frontend flows now consume review metadata:

- [frontend/src/app/transcribe/page.tsx](../frontend/src/app/transcribe/page.tsx): displays warning codes from transcription responses
- [frontend/src/app/field-form/page.tsx](../frontend/src/app/field-form/page.tsx): blocks automatic field fill when transcription or extraction requires review
- [frontend/src/app/survey/page.tsx](../frontend/src/app/survey/page.tsx): surfaces extraction validation issue codes
- [frontend/src/app/prescription/page.tsx](../frontend/src/app/prescription/page.tsx): surfaces extraction validation issue codes

## Known remaining gaps

- Recorder configuration is still browser-default and does not yet capture sample-rate or channel metadata
- Survey and prescription review UX is still basic; it shows issue codes but does not yet provide field-level confirmation widgets
- Scanner and patient conversation flows still need deeper schema-level alignment with the new review contract