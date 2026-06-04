'use client';

import { useState, useRef, useEffect, useCallback } from 'react';
import { voiceAPI, fieldSurveyAPI } from '@/lib/api';
import { nowIST } from '@/lib/timezone';
import { useTranslation } from '@/lib/i18n';
import { getAudioExtension, getBestMimeType, resolveRecordedMimeType } from '@/hooks/useAudioRecorder';
import { useGeoLocation } from '@/hooks/useGeoLocation';
import { getWorkerProfile } from '@/lib/settings';
import { isOnline, addToOfflineQueue } from '@/lib/offline';
import { exportTextToPdf } from '@/lib/pdf';
import { shareToWhatsApp } from '@/lib/share';
import { buildRecordedAudioDiagnostics, buildUploadedAudioDiagnostics, captureTrackSettings, getAudioCaptureConstraints, type AudioCaptureDiagnostics, type AudioTrackSettingsSnapshot } from '@/lib/audioDiagnostics';
import { getSupportedTranscriptionLanguage } from '@/lib/transcription';

// ---------- Constants ----------

const GENDER_OPTIONS = [
  { value: 'Male', labelKey: 'field_form.gender_male' },
  { value: 'Female', labelKey: 'field_form.gender_female' },
  { value: 'Other', labelKey: 'field_form.gender_other' },
] as const;
const PRESENCE_OPTIONS = [
  { value: 'Present', labelKey: 'field_form.presence_present' },
  { value: 'Absent', labelKey: 'field_form.presence_absent' },
] as const;
const TREATMENT_OPTIONS = [
  { value: 'RHCF', labelKey: 'field_form.treatment_rhcf' },
  { value: 'Others', labelKey: 'field_form.treatment_others' },
  { value: 'No', labelKey: 'field_form.treatment_no' },
] as const;
const YN_OPTIONS = ['Y', 'N'] as const;
const BLOCKING_AUDIO_WARNINGS = new Set(['audio_too_short', 'low_sample_rate', 'audio_metadata_invalid']);
const MIN_AUDIO_BYTES = 1200;
const MIN_AUDIO_SECONDS = 2;

interface FormData {
  response_id: string;
  date_time: string;
  rha_email: string;
  rha_name: string;
  branch_name: string;
  geo_location: string;
  village_name: string;
  household_number: string;
  patient_name: string;
  patient_gender: string;
  patient_age: string;
  patient_mobile_number: string;
  present_absent: string;
  under_treatment: string;
  aware_of_rhcf: string;
  patient_illness: string;
  eye_test: string;
  bp_reading: string;
  sugar_test: string;
  proposed_visit_date: string;
}

function generateId(): string {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) return crypto.randomUUID();
  return `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

/** Convert Bengali digits ০-৯ and Hindi/Devanagari digits ०-९ to ASCII 0-9 */
function indicToAscii(s: string): string {
  return s
    .replace(/[০-৯]/g, (c) => String(c.charCodeAt(0) - 0x09e6))
    .replace(/[०-९]/g, (c) => String(c.charCodeAt(0) - 0x0966));
}

function emptyForm(): FormData {
  return {
    response_id: generateId(),
    date_time: nowIST(),
    rha_email: '',
    rha_name: '',
    branch_name: '',
    geo_location: '',
    village_name: '',
    household_number: '',
    patient_name: '',
    patient_gender: '',
    patient_age: '',
    patient_mobile_number: '',
    present_absent: '',
    under_treatment: '',
    aware_of_rhcf: '',
    patient_illness: '',
    eye_test: '',
    bp_reading: '',
    sugar_test: '',
    proposed_visit_date: '',
  };
}

// ---------- Validation helpers ----------

interface ValidationIssue { field: string; message: string }

function validateForm(form: FormData): ValidationIssue[] {
  const issues: ValidationIssue[] = [];
  const age = parseInt(form.patient_age, 10);
  if (form.patient_age && (isNaN(age) || age < 0 || age > 150)) {
    issues.push({ field: 'patient_age', message: 'Age must be 0-150' });
  }
  if (form.patient_mobile_number && !/^\d{10}$/.test(form.patient_mobile_number)) {
    issues.push({ field: 'patient_mobile_number', message: 'Must be 10 digits' });
  }
  if (form.bp_reading && !/^\d{2,3}\/\d{2,3}$/.test(form.bp_reading)) {
    issues.push({ field: 'bp_reading', message: 'Format: systolic/diastolic' });
  }
  if (form.proposed_visit_date && isNaN(Date.parse(form.proposed_visit_date))) {
    issues.push({ field: 'proposed_visit_date', message: 'Invalid date' });
  }
  return issues;
}

// ---------- Component ----------

export default function FieldFormPage() {
  const { t, locale } = useTranslation();
  const geo = useGeoLocation(true);
  const fileRef = useRef<HTMLInputElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const requestedMimeTypeRef = useRef('');
  const chunksRef = useRef<Blob[]>([]);
  const trackSettingsRef = useRef<AudioTrackSettingsSnapshot | undefined>(undefined);
  const [audioDiagnostics, setAudioDiagnostics] = useState<AudioCaptureDiagnostics | null>(null);

  const [form, setForm] = useState<FormData>(emptyForm);
  const [transcript, setTranscript] = useState('');
  const [voiceFilled, setVoiceFilled] = useState(false);

  // Recording state
  const [recording, setRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Processing states
  const [transcribing, setTranscribing] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [warning, setWarning] = useState('');
  const [saved, setSaved] = useState(false);

  // Pre-fill system fields on mount
  useEffect(() => {
    const wp = getWorkerProfile();
    setForm((f) => ({
      ...f,
      rha_name: wp.name || f.rha_name,
      rha_email: wp.email || f.rha_email,
      branch_name: wp.branch || f.branch_name,
    }));
  }, []);

  // Sync GPS
  useEffect(() => {
    if (geo.coords) setForm((f) => ({ ...f, geo_location: geo.coords }));
  }, [geo.coords]);

  // Accept transcript handoff from /transcribe page
  const setField = useCallback((key: keyof FormData, value: string) => {
    setForm((f) => ({ ...f, [key]: value }));
  }, []);

  // ---- Audio Recording ----

  async function startRecording() {
    try {
      setWarning('');
      const stream = await navigator.mediaDevices.getUserMedia({ audio: getAudioCaptureConstraints() });
      trackSettingsRef.current = captureTrackSettings(stream);
      const mimeType = getBestMimeType();
      requestedMimeTypeRef.current = mimeType;
      const mr = new MediaRecorder(stream, mimeType ? { mimeType } : {});
      chunksRef.current = [];
      mr.ondataavailable = (e) => { if (e.data.size > 0) chunksRef.current.push(e.data); };
      mr.onstop = () => { stream.getTracks().forEach((t) => t.stop()); };
      mediaRecorderRef.current = mr;
      mr.start(1000);
      setRecording(true);
      setRecordingTime(0);
      timerRef.current = setInterval(() => setRecordingTime((t) => t + 1), 1000);
    } catch {
      setError(t('field_form.mic_error'));
    }
  }

  async function stopRecordingAndProcess() {
    const mr = mediaRecorderRef.current;
    if (!mr || mr.state !== 'recording') return;

    return new Promise<void>((resolve) => {
      mr.onstop = () => {
        mr.stream.getTracks().forEach((tk) => tk.stop());
        if (timerRef.current) clearInterval(timerRef.current);
        setRecording(false);
        const recordedMimeType = resolveRecordedMimeType(mr.mimeType, requestedMimeTypeRef.current);
        const blob = new Blob(chunksRef.current, { type: recordedMimeType });
        const ext = getAudioExtension(recordedMimeType);
        const file = new File([blob], `recording-${Date.now()}.${ext}`, { type: recordedMimeType });
        void buildRecordedAudioDiagnostics({
          blob,
          mimeType: recordedMimeType,
          durationSeconds: recordingTime,
          trackSettings: trackSettingsRef.current,
        }).then((metadata) => {
          setAudioDiagnostics(metadata);
          void processAudio(file, metadata);
        }).catch(() => {
          setAudioDiagnostics(null);
          void processAudio(file);
        });
        resolve();
      };
      mr.stop();
    });
  }

  // ---- File Upload ----

  function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setWarning('');
    buildUploadedAudioDiagnostics(file).then(setAudioDiagnostics).catch(() => setAudioDiagnostics(null));
    void processAudio(file);
  }

  const applyExtractedTranscript = useCallback(async (text: string) => {
    setExtracting(true);
    try {
      const extractResult = await voiceAPI.extract(text, 'patient_form');
      // Show validation issues as a warning but still apply whatever data was extracted
      if (extractResult.validation_issues?.length) {
        setWarning(extractResult.validation_issues.join('; '));
      }
      const data = extractResult.extracted_data || {};

      setForm((f) => {
        const updated = { ...f };
        const fieldMap: Record<string, keyof FormData> = {
          rha_name: 'rha_name',
          rha_email: 'rha_email',
          branch_name: 'branch_name',
          village_name: 'village_name',
          household_number: 'household_number',
          patient_name: 'patient_name',
          patient_gender: 'patient_gender',
          patient_age: 'patient_age',
          patient_mobile_number: 'patient_mobile_number',
          present_absent: 'present_absent',
          under_treatment: 'under_treatment',
          aware_of_rhcf: 'aware_of_rhcf',
          patient_illness: 'patient_illness',
          eye_test: 'eye_test',
          bp_reading: 'bp_reading',
          sugar_test: 'sugar_test',
          proposed_visit_date: 'proposed_visit_date',
        };

        for (const [extractKey, formKey] of Object.entries(fieldMap)) {
          const val = data[extractKey];
          if (val !== null && val !== undefined) {
            const str = indicToAscii(String(val));
            if (formKey === 'rha_name' || formKey === 'rha_email' || formKey === 'branch_name') {
              // Worker-profile fields: only fill if the user hasn't already set them.
              if (!updated[formKey] && str) updated[formKey] = str;
            } else {
              updated[formKey] = str;
            }
          }
        }
        return updated;
      });

      setVoiceFilled(true);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('field_form.process_error'));
    } finally {
      setExtracting(false);
    }
  }, [t]);

  useEffect(() => {
    try {
      const handoff = sessionStorage.getItem('transcribe_handoff');
      if (handoff) {
        setTranscript(handoff);
        sessionStorage.removeItem('transcribe_handoff');
        void applyExtractedTranscript(handoff);
      }
    } catch { /* SSR or quota */ }
  }, [applyExtractedTranscript]);

  const splitWarnings = useCallback((warnings: string[] = []) => {
    const blocking = warnings.filter((warningCode) => BLOCKING_AUDIO_WARNINGS.has(warningCode));
    const advisory = warnings.filter((warningCode) => !BLOCKING_AUDIO_WARNINGS.has(warningCode));
    return { blocking, advisory };
  }, []);

  // ---- Transcribe + Extract Pipeline ----

  async function processAudio(file: File, metadataOverride?: AudioCaptureDiagnostics) {
    setError('');
    setWarning('');
    setTranscribing(true);

    try {
      const diagnostics = metadataOverride || audioDiagnostics || await buildUploadedAudioDiagnostics(file);
      if (file.size < MIN_AUDIO_BYTES) {
        setError(t('field_form.empty_transcript'));
        setTranscribing(false);
        return;
      }
      if (
        diagnostics.captureSource === 'recorder' &&
        typeof diagnostics.durationSeconds === 'number' &&
        diagnostics.durationSeconds < MIN_AUDIO_SECONDS
      ) {
        setError(t('field_form.empty_transcript'));
        setTranscribing(false);
        return;
      }

      // Step 1: Transcribe with Whisper auto-detect (spoken language ≠ UI locale on many devices).
      // translate_to_english=true ensures the transcript is English regardless of what was spoken.
      const transcribeResult = await voiceAPI.transcribe(file, {
        language: getSupportedTranscriptionLanguage(locale),
        translate_to_english: true,
        context: 'patient_form',
        audio_metadata: diagnostics,
      });
      const text = transcribeResult.text || '';
      if (!text.trim()) {
        setError(t('field_form.empty_transcript'));
        setTranscribing(false);
        return;
      }
      setTranscript(text);
      const { blocking, advisory } = splitWarnings(transcribeResult.warnings || []);
      if (blocking.length > 0) {
        setError(blocking.join('; '));
        setTranscribing(false);
        return;
      }
      if (advisory.length > 0) setWarning(advisory.join('; '));
      setTranscribing(false);
      await applyExtractedTranscript(text);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('field_form.process_error'));
    } finally {
      setTranscribing(false);
      setExtracting(false);
    }
  }

  // ---- Save ----

  async function handleSave() {
    setError('');
    const issues = validateForm(form);
    if (issues.length > 0) {
      setError(issues.map((i) => `${i.field}: ${i.message}`).join('; '));
      return;
    }

    setSaving(true);
    try {
      const payload = {
        ...form,
        patient_age: form.patient_age ? parseInt(form.patient_age, 10) : null,
        transcript: transcript || null,
      };

      if (!isOnline()) {
        addToOfflineQueue('/api/field-survey/', 'POST', payload);
        setSaved(true);
        return;
      }

      await fieldSurveyAPI.create(payload);
      setSaved(true);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('field_form.save_error'));
    } finally {
      setSaving(false);
    }
  }

  function handleNewForm() {
    setForm(emptyForm());
    setTranscript('');
    setVoiceFilled(false);
    setSaved(false);
    setError('');
    setWarning('');
    // Re-apply worker profile
    const wp = getWorkerProfile();
    setForm((f) => ({
      ...f,
      rha_name: wp.name,
      rha_email: wp.email,
      branch_name: wp.branch,
      geo_location: geo.coords || '',
    }));
  }

  // ---- Export / Share helpers ----

  function buildFormText(): string {
    const dash = '—';
    const lines = [
      t('field_form.export_heading'),
      '─────────────────────────',
      `${t('field_form.response_id')}: ${form.response_id}`,
      `${t('field_form.date_time')}: ${form.date_time}`,
      `${t('field_form.rha_email')}: ${form.rha_email || dash}`,
      `${t('field_form.rha_name')}: ${form.rha_name || dash}`,
      `${t('field_form.branch_name')}: ${form.branch_name || dash}`,
      `${t('field_form.geo_location')}: ${form.geo_location || dash}`,
      '',
      t('field_form.export_section_patient'),
      `${t('field_form.village_name')}: ${form.village_name || dash}`,
      `${t('field_form.household_number')}: ${form.household_number || dash}`,
      `${t('field_form.patient_name')}: ${form.patient_name || dash}`,
      `${t('field_form.patient_gender')}: ${form.patient_gender || dash}`,
      `${t('field_form.patient_age')}: ${form.patient_age || dash}`,
      `${t('field_form.patient_mobile')}: ${form.patient_mobile_number || dash}`,
      `${t('field_form.present_absent')}: ${form.present_absent || dash}`,
      '',
      t('field_form.export_section_medical'),
      `${t('field_form.under_treatment')}: ${form.under_treatment || dash}`,
      `${t('field_form.aware_rhcf')}: ${form.aware_of_rhcf || dash}`,
      `${t('field_form.patient_illness')}: ${form.patient_illness || dash}`,
      `${t('field_form.eye_test')}: ${form.eye_test || dash}`,
      `${t('field_form.bp_reading')}: ${form.bp_reading || dash}`,
      `${t('field_form.sugar_test')}: ${form.sugar_test || dash}`,
      `${t('field_form.label_next_visit')}: ${form.proposed_visit_date || dash}`,
      '',
      t('field_form.export_footer'),
    ];
    return lines.join('\n');
  }

  async function handleExportPdf() {
    const dash = '—';
    const name = form.patient_name || 'patient';
    await exportTextToPdf(
      `field-form-${name}-${Date.now()}`,
      t('field_form.share_title'),
      [
        {
          heading: t('field_form.export_section_worker'),
          body: `${t('field_form.rha_name')}: ${form.rha_name || dash}\n${t('field_form.rha_email')}: ${form.rha_email || dash}\n${t('field_form.branch_name')}: ${form.branch_name || dash}\n${t('field_form.label_gps')}: ${form.geo_location || dash}\n${t('field_form.label_date')}: ${form.date_time}`,
        },
        {
          heading: t('field_form.export_section_patient'),
          body: `${t('field_form.patient_name')}: ${form.patient_name || dash}\n${t('field_form.village_name')}: ${form.village_name || dash}\n${t('field_form.household_number')}: ${form.household_number || dash}\n${t('field_form.patient_gender')}: ${form.patient_gender || dash}\n${t('field_form.patient_age')}: ${form.patient_age || dash}\n${t('field_form.patient_mobile')}: ${form.patient_mobile_number || dash}\n${t('field_form.present_absent')}: ${form.present_absent || dash}`,
        },
        {
          heading: t('field_form.export_section_medical'),
          body: `${t('field_form.under_treatment')}: ${form.under_treatment || dash}\n${t('field_form.aware_rhcf')}: ${form.aware_of_rhcf || dash}\n${t('field_form.patient_illness')}: ${form.patient_illness || dash}\n${t('field_form.eye_test')}: ${form.eye_test || dash}\n${t('field_form.bp_reading')}: ${form.bp_reading || dash}\n${t('field_form.sugar_test')}: ${form.sugar_test || dash}\n${t('field_form.label_next_visit')}: ${form.proposed_visit_date || dash}`,
        },
      ],
      locale,
    );
  }

  function handleShareWhatsApp() {
    shareToWhatsApp(t('field_form.share_title'), buildFormText());
  }

  function handleShareEmail() {
    const subject = encodeURIComponent(`${t('field_form.share_title')} — ${form.patient_name || '—'} — ${form.date_time}`);
    const body = encodeURIComponent(buildFormText());
    window.open(`mailto:?subject=${subject}&body=${body}`, '_self');
  }

  function handlePrint() {
    window.print();
  }

  // ---- Field style helpers ----

  function fieldClass(key: string, base = ''): string {
    const validationFail = validateForm(form).some((i) => i.field === key);
    if (validationFail) return `${base} border-red-400 bg-red-50`;
    if (voiceFilled) return `${base} border-green-400 bg-green-50`;
    return base;
  }

  const inputCls = 'w-full border rounded-lg px-3 py-2.5 text-sm focus:ring-2 focus:ring-seva-400 focus:border-seva-400 bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 text-gray-900 dark:text-gray-100 placeholder:text-gray-400 dark:placeholder:text-gray-500';
  const labelCls = 'block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1';

  const formatTime = (s: number) => `${Math.floor(s / 60).toString().padStart(2, '0')}:${(s % 60).toString().padStart(2, '0')}`;

  // ---- Render ----

  if (saved) {
    return (
      <div className="max-w-3xl mx-auto space-y-6 print:space-y-4">
        <div className="bg-green-50 border border-green-200 rounded-xl p-8 text-center space-y-4">
          <div className="text-4xl print:hidden">✅</div>
          <h2 className="text-xl font-bold text-green-800">{t('field_form.saved_title')}</h2>
          <p className="text-green-700 text-sm">ID: {form.response_id}</p>

          {/* Export bar */}
          <div className="flex flex-wrap justify-center gap-2 pt-2 print:hidden">
            <button
              onClick={handleExportPdf}
              className="px-4 py-2 bg-red-500 text-white rounded-lg text-sm font-medium hover:bg-red-600 flex items-center gap-1.5"
            >📄 {t('field_form.export_pdf')}</button>
            <button
              onClick={handleShareWhatsApp}
              className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700 flex items-center gap-1.5"
            >💬 {t('common.whatsapp')}</button>
            <button
              onClick={handleShareEmail}
              className="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm font-medium hover:bg-blue-600 flex items-center gap-1.5"
            >📧 {t('field_form.send_email')}</button>
            <button
              onClick={handlePrint}
              className="px-4 py-2 bg-gray-600 text-white rounded-lg text-sm font-medium hover:bg-gray-700 flex items-center gap-1.5"
            >🖨️ {t('field_form.print')}</button>
          </div>

          <button
            onClick={handleNewForm}
            className="px-6 py-2.5 bg-seva-600 text-white rounded-lg text-sm font-semibold hover:bg-seva-700 print:hidden"
          >
            {t('field_form.new_form')}
          </button>
        </div>

        {/* Print-friendly summary (visible only in print) */}
        <div className="hidden print:block bg-white p-6 text-sm whitespace-pre-line font-mono">{buildFormText()}</div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-5">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">{t('field_form.title')}</h1>
        <p className="text-gray-500 dark:text-gray-400 text-sm mt-1">{t('field_form.subtitle')}</p>
      </div>

      {/* Voice Fill Section */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border dark:border-gray-700 p-5 space-y-4">
        <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-100">{t('field_form.voice_section')}</h2>
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-900 dark:border-blue-800 dark:bg-blue-900/30 dark:text-blue-100">
          <p className="font-semibold">{t('field_form.autofill_guide_title')}</p>
          <ul className="mt-2 list-disc space-y-1 break-words pl-5 text-xs sm:text-sm">
            <li>{t('field_form.autofill_step_1')}</li>
            <li>{t('field_form.autofill_step_2')}</li>
            <li>{t('field_form.autofill_step_3')}</li>
            <li>{t('field_form.autofill_step_4')}</li>
            <li>{t('field_form.autofill_step_5')}</li>
            <li>{t('field_form.autofill_step_6')}</li>
          </ul>
        </div>
        <div className="flex flex-wrap gap-3 items-center">
          {!recording ? (
            <button
              onClick={startRecording}
              disabled={transcribing || extracting}
              className="px-5 py-2.5 bg-red-500 text-white rounded-lg text-sm font-semibold hover:bg-red-600 disabled:opacity-50 flex items-center gap-2"
            >
              <span className="text-lg">🎙️</span> {t('field_form.record_voice')}
            </button>
          ) : (
            <button
              onClick={stopRecordingAndProcess}
              className="px-5 py-2.5 bg-gray-800 text-white rounded-lg text-sm font-semibold hover:bg-gray-900 flex items-center gap-2 animate-pulse"
            >
              <span className="h-3 w-3 rounded-full bg-red-500 inline-block" />
              {t('field_form.stop_recording')} ({formatTime(recordingTime)})
            </button>
          )}

          <span className="text-gray-400 text-sm">{t('field_form.or')}</span>

          <button
            onClick={() => fileRef.current?.click()}
            disabled={transcribing || extracting || recording}
            className="px-5 py-2.5 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50 disabled:opacity-50"
          >
            📁 {t('field_form.upload_audio')}
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="audio/*"
            className="hidden"
            onChange={handleFileUpload}
          />
        </div>

        {/* Processing States */}
        {transcribing && (
          <div className="flex items-center gap-2 text-blue-600 text-sm">
            <div className="animate-spin w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full" />
            {t('field_form.transcribing')}
          </div>
        )}
        {extracting && (
          <div className="flex items-center gap-2 text-purple-600 text-sm">
            <div className="animate-spin w-4 h-4 border-2 border-purple-500 border-t-transparent rounded-full" />
            {t('field_form.extracting')}
          </div>
        )}

        {/* Transcript Preview */}
        {transcript && (
          <details className="text-sm">
            <summary className="cursor-pointer text-gray-600 dark:text-gray-300 font-medium">{t('field_form.show_transcript')}</summary>
            <pre className="mt-2 p-3 bg-gray-50 dark:bg-gray-700 rounded-lg whitespace-pre-wrap text-gray-700 dark:text-gray-300 text-xs max-h-40 overflow-y-auto">{transcript}</pre>
          </details>
        )}

        {voiceFilled && (
          <div className="flex flex-wrap gap-4 text-xs text-gray-500">
            <span className="flex items-center gap-1">
              <span className="w-3 h-3 rounded border-2 border-green-400 bg-green-50 inline-block" />
              {t('field_form.confident')}
            </span>
          </div>
        )}
      </div>

      {/* System Fields (collapsible) */}
      <details className="bg-white dark:bg-gray-800 rounded-xl border dark:border-gray-700" open>
        <summary className="p-4 cursor-pointer text-sm font-semibold text-gray-700 dark:text-gray-300">{t('field_form.system_fields')}</summary>
        <div className="px-5 pb-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelCls}>{t('field_form.response_id')}</label>
            <input className={`${inputCls} bg-gray-100 dark:bg-gray-700 dark:text-gray-400`} value={form.response_id} readOnly />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.date_time')}</label>
            <input className={`${inputCls} bg-gray-100 dark:bg-gray-700 dark:text-gray-400`} value={form.date_time} readOnly />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.rha_email')}</label>
            <input
              className={inputCls}
              value={form.rha_email}
              onChange={(e) => setField('rha_email', e.target.value)}
              placeholder="worker@ngo.org"
            />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.geo_location')}</label>
            <div className="flex items-center gap-2">
              <input
                className={`${inputCls} flex-1`}
                value={form.geo_location}
                onChange={(e) => setField('geo_location', e.target.value)}
                placeholder="lat,lng"
              />
              {geo.loading && <span className="text-xs text-blue-500 animate-pulse">📍</span>}
              {geo.coords && <span className="text-xs text-green-600" title={`±${geo.accuracy}m`}>✅ ±{geo.accuracy}m</span>}
              {geo.error && (
                <button onClick={geo.retry} className="text-xs text-red-500 underline">{t('field_form.retry_gps')}</button>
              )}
            </div>
          </div>
        </div>
      </details>

      {/* Worker Info Fields */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border dark:border-gray-700 p-5 space-y-4">
        <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">{t('field_form.worker_info')}</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelCls}>{t('field_form.rha_name')}</label>
            <input
              className={`${inputCls} ${fieldClass('rha_name')}`}
              value={form.rha_name}
              onChange={(e) => setField('rha_name', e.target.value)}
            />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.branch_name')}</label>
            <input
              className={`${inputCls} ${fieldClass('branch_name')}`}
              value={form.branch_name}
              onChange={(e) => setField('branch_name', e.target.value)}
            />
          </div>
        </div>
      </div>

      {/* Patient Info Fields */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border dark:border-gray-700 p-5 space-y-4">
        <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">{t('field_form.patient_info')}</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelCls}>{t('field_form.village_name')}</label>
            <input className={`${inputCls} ${fieldClass('village_name')}`} value={form.village_name} onChange={(e) => setField('village_name', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.household_number')}</label>
            <input className={`${inputCls} ${fieldClass('household_number')}`} value={form.household_number} onChange={(e) => setField('household_number', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.patient_name')}</label>
            <input className={`${inputCls} ${fieldClass('patient_name')}`} value={form.patient_name} onChange={(e) => setField('patient_name', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.patient_gender')}</label>
            <select className={`${inputCls} ${fieldClass('patient_gender')}`} value={form.patient_gender} onChange={(e) => setField('patient_gender', e.target.value)}>
              <option value="">—</option>
              {GENDER_OPTIONS.map((g) => <option key={g.value} value={g.value}>{t(g.labelKey)}</option>)}
            </select>
          </div>
          <div>
            <label className={labelCls}>{t('field_form.patient_age')}</label>
            <input type="number" min="0" max="150" className={`${inputCls} ${fieldClass('patient_age')}`} value={form.patient_age} onChange={(e) => setField('patient_age', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.patient_mobile')}</label>
            <input type="tel" inputMode="numeric" maxLength={10} className={`${inputCls} ${fieldClass('patient_mobile_number')}`} value={form.patient_mobile_number} onChange={(e) => setField('patient_mobile_number', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.present_absent')}</label>
            <select className={`${inputCls} ${fieldClass('present_absent')}`} value={form.present_absent} onChange={(e) => setField('present_absent', e.target.value)}>
              <option value="">—</option>
              {PRESENCE_OPTIONS.map((p) => <option key={p.value} value={p.value}>{t(p.labelKey)}</option>)}
            </select>
          </div>
        </div>
      </div>

      {/* Medical Info Fields */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border dark:border-gray-700 p-5 space-y-4">
        <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">{t('field_form.medical_info')}</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelCls}>{t('field_form.under_treatment')}</label>
            <select className={`${inputCls} ${fieldClass('under_treatment')}`} value={form.under_treatment} onChange={(e) => setField('under_treatment', e.target.value)}>
              <option value="">—</option>
              {TREATMENT_OPTIONS.map((o) => <option key={o.value} value={o.value}>{t(o.labelKey)}</option>)}
            </select>
          </div>
          <div>
            <label className={labelCls}>{t('field_form.aware_rhcf')}</label>
            <select className={`${inputCls} ${fieldClass('aware_of_rhcf')}`} value={form.aware_of_rhcf} onChange={(e) => setField('aware_of_rhcf', e.target.value)}>
              <option value="">—</option>
              {YN_OPTIONS.map((o) => <option key={o} value={o}>{o === 'Y' ? t('common.yes') : t('common.no')}</option>)}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className={labelCls}>{t('field_form.patient_illness')}</label>
            <textarea rows={2} className={`${inputCls} ${fieldClass('patient_illness')}`} value={form.patient_illness} onChange={(e) => setField('patient_illness', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.eye_test')}</label>
            <select className={`${inputCls} ${fieldClass('eye_test')}`} value={form.eye_test} onChange={(e) => setField('eye_test', e.target.value)}>
              <option value="">—</option>
              {YN_OPTIONS.map((o) => <option key={o} value={o}>{o === 'Y' ? t('common.yes') : t('common.no')}</option>)}
            </select>
          </div>
          <div>
            <label className={labelCls}>{t('field_form.bp_reading')}</label>
            <input className={`${inputCls} ${fieldClass('bp_reading')}`} value={form.bp_reading} onChange={(e) => setField('bp_reading', e.target.value)} placeholder="120/80" />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.sugar_test')}</label>
            <input className={`${inputCls} ${fieldClass('sugar_test')}`} value={form.sugar_test} onChange={(e) => setField('sugar_test', e.target.value)} placeholder="mg/dL" />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.proposed_visit_date')}</label>
            <input type="date" className={`${inputCls} ${fieldClass('proposed_visit_date')}`} value={form.proposed_visit_date} onChange={(e) => setField('proposed_visit_date', e.target.value)} />
          </div>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">{error}</div>
      )}

      {warning && !error && (
        <div className="bg-amber-50 border border-amber-200 text-amber-700 rounded-lg p-3 text-sm">{warning}</div>
      )}

      {/* Actions */}
      <div className="flex flex-wrap items-center gap-3 pb-8 print:hidden">
        <button
          onClick={handleSave}
          disabled={saving || transcribing || extracting}
          className="px-6 py-2.5 bg-seva-600 text-white rounded-lg text-sm font-semibold hover:bg-seva-700 disabled:opacity-50"
        >
          {saving ? t('common.saving') : t('common.save')}
        </button>
        <button
          onClick={handleNewForm}
          className="px-6 py-2.5 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50"
        >
          {t('field_form.clear_form')}
        </button>

        <span className="w-px h-6 bg-gray-200 hidden sm:block" />

        <button onClick={handleExportPdf} className="px-3 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg flex items-center gap-1" title={t('field_form.export_pdf')}>📄 PDF</button>
        <button onClick={handleShareWhatsApp} className="px-3 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg flex items-center gap-1" title={t('common.whatsapp')}>💬 WhatsApp</button>
        <button onClick={handleShareEmail} className="px-3 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg flex items-center gap-1" title={t('field_form.send_email')}>📧 Email</button>
        <button onClick={handlePrint} className="px-3 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg flex items-center gap-1" title={t('field_form.print')}>🖨️ {t('field_form.print')}</button>
      </div>
    </div>
  );
}
