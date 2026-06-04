'use client';

import { useState, useRef, useEffect } from 'react';
import { voiceAPI, reportsAPI, scannerAPI, patientsAPI } from '@/lib/api';
import { buildUploadedAudioDiagnostics } from '@/lib/audioDiagnostics';
import { useTranslation } from '@/lib/i18n';
import { exportPrescriptionPdf } from '@/lib/pdf';
import { getDoctorProfile } from '@/lib/settings';
import { useAudioRecorder } from '@/hooks/useAudioRecorder';
import { getSupportedTranscriptionLanguage } from '@/lib/transcription';
import type { PrescriptionDraft, PrescriptionMedication, HistoricalComparison, Patient } from '@/lib/types';

const EMPTY_MED: PrescriptionMedication = {
  name: '', dosage: '', frequency: '', duration: '', route: 'oral', instructions: '', confidence: 'low',
};

export default function PrescriptionPage() {
  const { t, locale } = useTranslation();
  const fileRef = useRef<HTMLInputElement>(null);
  const historyRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [context, setContext] = useState('');
  const [transcribing, setTranscribing] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [loading, setLoading] = useState(false);
  const [draft, setDraft] = useState<PrescriptionDraft | null>(null);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [savedId, setSavedId] = useState<number | null>(null);
  const [historyFiles, setHistoryFiles] = useState<File[]>([]);
  const [historyOcrText, setHistoryOcrText] = useState('');
  const [ocrLoading, setOcrLoading] = useState(false);
  const recorder = useAudioRecorder();

  // Patient selection
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState<number | null>(null);
  const [patientsLoading, setPatientsLoading] = useState(false);

  // Doctor verification
  const [verified, setVerified] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [prescriptionId, setPrescriptionId] = useState<number | null>(null);

  // Accept transcript handoff from /transcribe page
  useEffect(() => {
    try {
      const handoff = sessionStorage.getItem('transcribe_handoff');
      if (handoff) {
        setTranscript(handoff);
        sessionStorage.removeItem('transcribe_handoff');
      }
    } catch { /* SSR or quota */ }
  }, []);

  // Load patients list for selector
  useEffect(() => {
    setPatientsLoading(true);
    patientsAPI.list().then(setPatients).catch(() => {}).finally(() => setPatientsLoading(false));
  }, []);

  // Auto-select patient from URL query param
  useEffect(() => {
    try {
      const params = new URLSearchParams(window.location.search);
      const pid = params.get('patient_id');
      if (pid) setSelectedPatientId(parseInt(pid));
    } catch { /* SSR */ }
  }, []);

  async function handleTranscribe() {
    const audioFile = file || recorder.audioFile;
    if (!audioFile) return;
    setTranscribing(true);
    setError('');
    try {
      const audioMetadata = file ? await buildUploadedAudioDiagnostics(audioFile) : recorder.audioDiagnostics || undefined;
      const transcriptionContext = [context, historyOcrText && `--- HISTORICAL REPORTS ---\n${historyOcrText}`]
        .filter(Boolean)
        .join('\n\n');
      const res = await voiceAPI.transcribeLong(audioFile, {
        mode: 'prescription',
        language: getSupportedTranscriptionLanguage(locale),
        translate_to_english: true,
        with_diarization: true,
        num_speakers: 2,
        context: transcriptionContext || undefined,
        audio_metadata: audioMetadata,
      });
      setTranscript(res.transcript);
      recorder.clearRecording();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('errors.transcription_failed'));
    } finally {
      setTranscribing(false);
    }
  }

  async function handleOcrHistory() {
    if (!historyFiles.length) return;
    setOcrLoading(true);
    setError('');
    try {
      const texts: string[] = [];
      for (const f of historyFiles) {
        const doc = await scannerAPI.scan(f, 'health_record');
        if (doc.extracted_text) texts.push(doc.extracted_text);
      }
      setHistoryOcrText(texts.join('\n---\n'));
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('errors.ocr_failed'));
    } finally {
      setOcrLoading(false);
    }
  }

  async function handleExtract() {
    if (!transcript.trim()) return;
    setLoading(true);
    setError('');
    try {
      const fullContext = [context, historyOcrText && `--- HISTORICAL REPORTS ---\n${historyOcrText}`].filter(Boolean).join('\n\n');
      const res = await voiceAPI.extract(transcript, 'prescription', fullContext || undefined);
      // Show validation issues as a warning; still render the draft so user can correct it
      if (res.requires_review && (res.validation_issues?.length ?? 0) > 0) {
        setError(res.validation_issues?.join('; ') || '');
      }
      if (res.extracted_data) {
        setDraft(res.extracted_data as unknown as PrescriptionDraft);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('errors.extraction_failed'));
    } finally {
      setLoading(false);
    }
  }

  function updateField<K extends keyof PrescriptionDraft>(key: K, value: PrescriptionDraft[K]) {
    if (draft) setDraft({ ...draft, [key]: value });
  }

  function updateMed(index: number, field: keyof PrescriptionMedication, value: string) {
    if (!draft) return;
    const meds = [...(draft.medications ?? [])];
    meds[index] = { ...meds[index], [field]: value };
    setDraft({ ...draft, medications: meds });
  }

  function addMed() {
    if (!draft) return;
    setDraft({ ...draft, medications: [...(draft.medications ?? []), { ...EMPTY_MED }] });
  }

  function removeMed(index: number) {
    if (!draft) return;
    setDraft({ ...draft, medications: (draft.medications ?? []).filter((_, i) => i !== index) });
  }

  async function handleExportPdf() {
    if (!draft) return;
    if (!verified) { setError(t('errors.prescription_verify_first_export')); return; }
    const name = draft.patient_name || 'patient';
    const doc = getDoctorProfile();
    const docInfo = (doc.name || doc.clinic) ? doc : undefined;
    await exportPrescriptionPdf(`prescription-${name}-${Date.now()}`, draft, docInfo, locale, true);
  }

  function handlePrint() {
    if (!verified) { setError(t('errors.prescription_verify_first_print')); return; }
    window.print();
  }

  async function handleVerify() {
    const doc = getDoctorProfile();
    if (!doc.name || !doc.registration) {
      setError(t('errors.prescription_configure_doctor'));
      return;
    }
    setVerifying(true);
    try {
      // Save prescription to backend if linked to a patient
      if (selectedPatientId && draft) {
        const rx = await patientsAPI.createPrescription(
          selectedPatientId,
          JSON.stringify(draft),
          undefined,
        );
        setPrescriptionId(rx.id);
        // Now verify it
        await patientsAPI.verifyPrescription(rx.id, doc.name, doc.registration);
      }
      setVerified(true);
    } catch (e: unknown) {
      // Even without backend, allow local verification
      setVerified(true);
    } finally {
      setVerifying(false);
    }
  }

  async function handleSave() {
    if (!draft) return;
    setSaving(true);
    try {
      const report = await reportsAPI.createReport({
        report_type: 'prescription',
        title: `Prescription Draft — ${draft.patient_name || 'Unknown'} — ${new Date().toLocaleDateString('en-IN')}`,
        content: JSON.stringify(draft),
        children_count: 0,
        mothers_count: 0,
        visits_count: 1,
        worker_name: '',
        report_date: new Date().toISOString().split('T')[0],
      });
      setSavedId(report.id);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('errors.save_failed'));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
        {t('prescription_title') || 'Prescription Workflow'}
      </h1>
      <p className="text-gray-600 dark:text-gray-400">
        {t('prescription_desc') || 'Record a doctor-patient consultation, auto-generate an editable prescription draft, export as PDF.'}
      </p>

      {/* Disclaimer */}
      <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-3">
        <p className="text-sm text-amber-800 dark:text-amber-300">
          <strong>{t('prescription_disclaimer_important')}</strong> {t('prescription_disclaimer_text')}
        </p>
      </div>

      {/* Patient Selector */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-4 space-y-3">
        <h2 className="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-2">
          🏥 {t('prescription_link_patient')}
        </h2>
        <select
          value={selectedPatientId ?? ''}
          onChange={e => setSelectedPatientId(e.target.value ? parseInt(e.target.value) : null)}
          className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
        >
          <option value="">— {t('prescription_no_patient')} —</option>
          {patientsLoading && <option disabled>{t('prescription_loading_patients')}</option>}
          {patients.map(p => (
            <option key={p.id} value={p.id}>
              {p.name} ({p.type}{p.age ? `, ${p.age}y` : ''}{p.age_months ? `, ${p.age_months}m` : ''})
            </option>
          ))}
        </select>
        {selectedPatientId && (() => {
          const p = patients.find(x => x.id === selectedPatientId);
          return p ? (
            <div className="text-xs text-gray-500 flex flex-wrap gap-x-4 gap-y-1">
              <span><strong>{t('common.type')}:</strong> {p.type}</span>
              {p.gender && <span><strong>{t('prescription_gender')}:</strong> {p.gender}</span>}
              {p.phone && <span><strong>{t('common.phone')}:</strong> {p.phone}</span>}
              {p.classification && <span><strong>{t('prescription_classification')}</strong> {p.classification}</span>}
              {p.risk_level && p.risk_level !== 'normal' && <span className="text-red-600"><strong>{t('prescription_risk')}</strong> {p.risk_level}</span>}
            </div>
          ) : null;
        })()}
      </div>

      {/* Step 1 */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <span className="w-7 h-7 rounded-full bg-teal-100 dark:bg-teal-900/40 text-teal-600 dark:text-teal-400 text-sm flex items-center justify-center font-bold">1</span>
          {t('prescription_step1')}
        </h2>

        {/* In-app recording */}
        <div className="flex items-center gap-3 flex-wrap">
          {recorder.isRecording ? (
            <button onClick={recorder.stopRecording} className="px-4 py-2 bg-red-600 text-white rounded-lg text-sm font-medium hover:bg-red-700 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-white animate-pulse" /> {t('prescription_stop_recording')} ({recorder.duration}s)
            </button>
          ) : (
            <button onClick={recorder.startRecording} className="px-4 py-2 bg-teal-600 text-white rounded-lg text-sm font-medium hover:bg-teal-700 flex items-center gap-2">
              🎤️ {t('prescription_record')}
            </button>
          )}
          {recorder.audioFile && <span className="text-xs text-green-600 dark:text-green-400">{t('prescription_recording_ready')} ({recorder.duration}s)</span>}
          {recorder.error && <span className="text-xs text-red-500">{recorder.error}</span>}
        </div>

        <div className="text-xs text-gray-400">{t('prescription_or_upload')}</div>
        <input
          ref={fileRef}
          type="file"
          accept="audio/*"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:bg-teal-50 file:text-teal-600 hover:file:bg-teal-100 dark:file:bg-teal-900/30 dark:file:text-teal-400"
        />

        {/* Historical reports upload (B3) */}
        <div className="border-t border-gray-200 dark:border-gray-700 pt-3 space-y-2">
          <label className="block text-xs font-medium text-gray-500">{t('prescription_upload_past')}</label>
          <input
            ref={historyRef}
            type="file"
            accept="image/*,.pdf"
            multiple
            onChange={(e) => setHistoryFiles(Array.from(e.target.files || []))}
            className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:bg-gray-50 file:text-gray-600 hover:file:bg-gray-100 dark:file:bg-gray-800 dark:file:text-gray-400"
          />
          {historyFiles.length > 0 && (
            <button
              onClick={handleOcrHistory}
              disabled={ocrLoading}
              className="px-4 py-1.5 bg-indigo-600 text-white rounded-lg text-xs font-medium hover:bg-indigo-700 disabled:opacity-50"
            >
              {ocrLoading ? t('prescription_scanning') : `${t('prescription_scan_reports')} (${historyFiles.length})`}
            </button>
          )}
          {historyOcrText && <p className="text-xs text-green-600">{t('prescription_reports_ready')}</p>}
        </div>

        <textarea
          value={context}
          onChange={(e) => setContext(e.target.value)}
          placeholder={t('prescription_context')}
          rows={2}
          className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
        />
        <button
          onClick={handleTranscribe}
          disabled={(!file && !recorder.audioFile) || transcribing}
          className="px-5 py-2 bg-teal-600 text-white rounded-lg text-sm font-medium hover:bg-teal-700 disabled:opacity-50"
        >
          {transcribing ? t('common.loading') : t('prescription_transcribe')}
        </button>
      </div>

      {/* Step 2: Transcript */}
      {transcript && (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <span className="w-7 h-7 rounded-full bg-teal-100 dark:bg-teal-900/40 text-teal-600 dark:text-teal-400 text-sm flex items-center justify-center font-bold">2</span>
            {t('prescription_step2')}
          </h2>
          <textarea
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            rows={8}
            className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm font-mono"
          />
          <button
            onClick={handleExtract}
            disabled={loading || !transcript.trim()}
            className="px-5 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700 disabled:opacity-50"
          >
            {loading ? t('dashboard.generating') : t('prescription_generate')}
          </button>
        </div>
      )}

      {error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4">
          <p className="text-red-700 dark:text-red-400">{error}</p>
        </div>
      )}

      {/* Step 3: Editable Prescription Draft */}
      {draft && (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-5">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <span className="w-7 h-7 rounded-full bg-teal-100 dark:bg-teal-900/40 text-teal-600 dark:text-teal-400 text-sm flex items-center justify-center font-bold">3</span>
            {t('prescription_step3')}
          </h2>

          {/* Patient info */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('prescription_patient_name')}</label>
              <input
                value={draft.patient_name || ''}
                onChange={(e) => updateField('patient_name', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('common.age')}</label>
              <input
                value={draft.patient_age || ''}
                onChange={(e) => updateField('patient_age', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('prescription_gender')}</label>
              <select
                value={draft.patient_gender || ''}
                onChange={(e) => updateField('patient_gender', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
              >
                <option value="">—</option>
                <option value="Male">{t('prescription_gender_male')}</option>
                <option value="Female">{t('prescription_gender_female')}</option>
                <option value="Other">{t('prescription_gender_other')}</option>
              </select>
            </div>
          </div>

          {/* Diagnosis */}
          <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('prescription_diagnosis')}</label>
            <input
              value={draft.diagnosis || ''}
              onChange={(e) => updateField('diagnosis', e.target.value)}
              className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
            />
          </div>

          {/* Chief Complaints */}
          <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('prescription_chief_complaints')}</label>
            <textarea
              value={draft.chief_complaints?.join('\n') || ''}
              onChange={(e) => updateField('chief_complaints', e.target.value.split('\n').filter(Boolean))}
              rows={2}
              placeholder="One per line"
              className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
            />
          </div>

          {/* Medications (Rx) */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-sm font-bold text-gray-700 dark:text-gray-300">{t('prescription_medications')}</h3>
              <button onClick={addMed} className="text-xs px-3 py-1 bg-teal-100 dark:bg-teal-900/30 text-teal-700 dark:text-teal-400 rounded-lg hover:bg-teal-200">
                {t('prescription_add_med')}
              </button>
            </div>
            <div className="space-y-3">
              {draft.medications?.map((med, i) => (
                <div key={i} className="p-3 bg-gray-50 dark:bg-gray-900 rounded-lg space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-gray-500">#{i + 1}</span>
                    {med.confidence && med.confidence !== 'high' && (
                      <span className="text-xs px-2 py-0.5 rounded-full bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400">
                        {med.confidence} {t('prescription_confidence')}
                      </span>
                    )}
                    <button onClick={() => removeMed(i)} className="text-xs text-red-500 hover:text-red-700">{t('prescription_remove_med')}</button>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    <div className="col-span-2 sm:col-span-1">
                      <label className="block text-xs text-gray-500">{t('prescription_drug_name')}</label>
                      <input value={med.name || ''} onChange={(e) => updateMed(i, 'name', e.target.value)}
                        className="w-full rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm" />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-500">{t('prescription_dosage')}</label>
                      <input value={med.dosage || ''} onChange={(e) => updateMed(i, 'dosage', e.target.value)}
                        className="w-full rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm" />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-500">{t('prescription_frequency')}</label>
                      <input value={med.frequency || ''} onChange={(e) => updateMed(i, 'frequency', e.target.value)}
                        className="w-full rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm" />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-500">{t('prescription_duration')}</label>
                      <input value={med.duration || ''} onChange={(e) => updateMed(i, 'duration', e.target.value)}
                        className="w-full rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm" />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-500">{t('prescription_route')}</label>
                      <select value={med.route || 'oral'} onChange={(e) => updateMed(i, 'route', e.target.value)}
                        className="w-full rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm">
                        <option value="oral">{t('prescription_route_oral')}</option>
                        <option value="topical">{t('prescription_route_topical')}</option>
                        <option value="injection">{t('prescription_route_injection')}</option>
                        <option value="inhalation">{t('prescription_route_inhalation')}</option>
                        <option value="sublingual">{t('prescription_route_sublingual')}</option>
                      </select>
                    </div>
                    <div className="col-span-2 sm:col-span-3">
                      <label className="block text-xs text-gray-500">{t('prescription_instructions')}</label>
                      <input value={med.instructions || ''} onChange={(e) => updateMed(i, 'instructions', e.target.value)}
                        className="w-full rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm" />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Investigations */}
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">{t('prescription_investigations')}</label>
            <textarea
              value={draft.investigations_ordered?.join('\n') || ''}
              onChange={(e) => updateField('investigations_ordered', e.target.value.split('\n').filter(Boolean))}
              rows={2}
              placeholder="One per line"
              className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
            />
          </div>

          {/* Advice */}
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">{t('prescription_advice')}</label>
            <textarea
              value={draft.advice?.join('\n') || ''}
              onChange={(e) => updateField('advice', e.target.value.split('\n').filter(Boolean))}
              rows={2}
              placeholder="One per line"
              className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
            />
          </div>

          {/* Follow-up & Referral */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('prescription_follow_up')}</label>
              <input
                value={draft.follow_up || ''}
                onChange={(e) => updateField('follow_up', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('prescription_referral')}</label>
              <input
                value={draft.referral || ''}
                onChange={(e) => updateField('referral', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
              />
            </div>
          </div>

          {/* Red flags */}
          {draft.red_flags?.length > 0 && (
            <div className="bg-red-50 dark:bg-red-900/20 p-3 rounded-lg">
              <h3 className="text-sm font-bold text-red-700 dark:text-red-400 mb-1">{t('prescription_red_flags')}</h3>
              <ul className="list-disc list-inside text-sm text-red-600 dark:text-red-400 space-y-1">
                {draft.red_flags.map((f, i) => <li key={i}>{f}</li>)}
              </ul>
            </div>
          )}

          {/* Historical comparison (B3) */}
          {draft.historical_comparison && (
            <div className="bg-indigo-50 dark:bg-indigo-900/20 p-4 rounded-lg space-y-2">
              <h3 className="text-sm font-bold text-indigo-700 dark:text-indigo-400">{t('prescription_historical_comparison')}</h3>
              {draft.historical_comparison.anomalies?.length ? (
                <div>
                  <span className="text-xs font-semibold text-red-600">{t('prescription_anomalies')}</span>
                  <ul className="list-disc list-inside text-sm text-red-600 dark:text-red-400">{draft.historical_comparison.anomalies.map((a, i) => <li key={i}>{a}</li>)}</ul>
                </div>
              ) : null}
              {draft.historical_comparison.improvements?.length ? (
                <div>
                  <span className="text-xs font-semibold text-green-600">{t('prescription_improvements')}</span>
                  <ul className="list-disc list-inside text-sm text-green-600 dark:text-green-400">{draft.historical_comparison.improvements.map((a, i) => <li key={i}>{a}</li>)}</ul>
                </div>
              ) : null}
              {draft.historical_comparison.concerns?.length ? (
                <div>
                  <span className="text-xs font-semibold text-amber-600">{t('prescription_concerns')}</span>
                  <ul className="list-disc list-inside text-sm text-amber-600 dark:text-amber-400">{draft.historical_comparison.concerns.map((a, i) => <li key={i}>{a}</li>)}</ul>
                </div>
              ) : null}
            </div>
          )}

          {/* Doctor Verification Gate */}
          <div className={`p-4 rounded-lg border-2 ${verified ? 'bg-green-50 border-green-300' : 'bg-gray-50 border-gray-200 dark:bg-gray-900 dark:border-gray-700'}`}>
            <label className="flex items-start gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={verified}
                onChange={() => { if (!verified) handleVerify(); }}
                disabled={verified || verifying}
                className="mt-1 w-5 h-5 rounded border-gray-300 text-green-600 focus:ring-green-500"
              />
              <div>
                <span className="text-sm font-semibold text-gray-800 dark:text-gray-200">
                  {verified ? `✅ ${t('prescription_verified_label')}` : t('prescription_verify_label')}
                </span>
                <p className="text-xs text-gray-500 mt-1">
                  {verified
                    ? `${t('prescription_verified_by')} ${getDoctorProfile().name || '—'} (Reg: ${getDoctorProfile().registration || '—'})`
                    : t('prescription_verify_hint')}
                </p>
                {verifying && <p className="text-xs text-seva-600 mt-1 animate-pulse">{t('prescription_verifying')}</p>}
              </div>
            </label>
          </div>

          {/* Actions */}
          <div className="flex flex-wrap items-center gap-4 pt-2">
            <button
              onClick={handleExportPdf}
              disabled={!verified}
              className="px-5 py-2 bg-gray-800 dark:bg-gray-200 text-white dark:text-gray-900 rounded-lg text-sm font-medium hover:bg-gray-900 dark:hover:bg-gray-300 disabled:opacity-40 disabled:cursor-not-allowed"
            >
              {t('prescription_export_pdf')}
            </button>
            <button
              onClick={handlePrint}
              disabled={!verified}
              className="px-5 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 print:hidden disabled:opacity-40 disabled:cursor-not-allowed"
            >
              🖨️ {t('prescription_print')}
            </button>
            <button
              onClick={handleSave}
              disabled={saving || savedId !== null}
              className="px-5 py-2 bg-teal-600 text-white rounded-lg text-sm font-medium hover:bg-teal-700 disabled:opacity-50"
            >
              {saving ? t('prescription_saving') : savedId ? t('prescription_saved') : t('prescription_save_draft')}
            </button>
            {savedId && (
              <span className="text-sm text-green-600 dark:text-green-400">
                {t('prescription_saved_as')}{savedId}
              </span>
            )}
            {!verified && (
              <span className="text-xs text-amber-600">🔒 {t('prescription_verify_to_export')}</span>
            )}
          </div>

          {/* Disclaimer footer */}
          <p className="text-xs text-gray-400 italic border-t pt-3 mt-2">
            {draft.disclaimer || t('prescription_disclaimer_default')}
          </p>
        </div>
      )}
    </div>
  );
}
