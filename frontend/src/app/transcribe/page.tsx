'use client';

import { useEffect, useState, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { voiceAPI, translationAPI } from '@/lib/api';
import { buildUploadedAudioDiagnostics } from '@/lib/audioDiagnostics';
import { useTranslation } from '@/lib/i18n';
import { useAudioRecorder } from '@/hooks/useAudioRecorder';
import { getSupportedTranscriptionLanguage, type SupportedTranscriptionLanguage } from '@/lib/transcription';
import type { TranscribeLongResult, TranscriptSegment } from '@/lib/types';

const LANGUAGES = [
  { code: 'en', labelKey: 'transcribe_lang_en' },
  { code: 'hi', labelKey: 'transcribe_lang_hi' },
  { code: 'bn', labelKey: 'transcribe_lang_bn' },
];

export default function TranscribePage() {
  const { t, locale } = useTranslation();
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [language, setLanguage] = useState<SupportedTranscriptionLanguage>('en');
  const [withDiarization, setWithDiarization] = useState(false);
  const [numSpeakers, setNumSpeakers] = useState(2);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<TranscribeLongResult | null>(null);
  const [error, setError] = useState('');
  const [translating, setTranslating] = useState(false);
  const [englishText, setEnglishText] = useState('');
  const recorder = useAudioRecorder();

  useEffect(() => {
    setLanguage(getSupportedTranscriptionLanguage(locale));
  }, [locale]);

  async function handleTranscribe() {
    const audioFile = file || recorder.audioFile;
    if (!audioFile) return;
    setLoading(true);
    setError('');
    setResult(null);

    try {
      const audioMetadata = file ? await buildUploadedAudioDiagnostics(audioFile) : recorder.audioDiagnostics || undefined;
      const res = await voiceAPI.transcribeLong(audioFile, {
        language,
        translate_to_english: true,
        with_diarization: withDiarization,
        num_speakers: withDiarization ? numSpeakers : undefined,
        audio_metadata: audioMetadata,
      });
      setResult(res);
      setEnglishText('');
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('errors.transcription_failed'));
    } finally {
      setLoading(false);
    }
  }

  function formatTime(seconds: number | null): string {
    if (seconds === null || seconds === undefined) return '';
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
  }

  function copyTranscript() {
    if (!result) return;
    const text = result.segments?.length
      ? result.segments.map(s => `[${s.speaker}] ${s.text}`).join('\n')
      : result.transcript;
    navigator.clipboard.writeText(text);
  }

  async function handleTranslateToEnglish() {
    if (!result?.transcript) return;
    setTranslating(true);
    setError('');
    try {
      const res = await translationAPI.translate(result.transcript, 'en');
      setEnglishText(res.translated_text);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('errors.translation_failed'));
    } finally {
      setTranslating(false);
    }
  }

  function sendToWorkflow(path: string) {
    if (!result) return;
    const text = (englishText || result.transcript || '').trim();
    if (!text) {
      setError(t('errors.transcription_failed'));
      return;
    }
    // Warn about review flags but never block navigation — user can verify on the target page
    if (result.warnings?.length) {
      setError(result.warnings.join(', '));
    }
    try { sessionStorage.setItem('transcribe_handoff', text); } catch { /* quota */ }
    router.push(path);
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
        {t('transcribe_title') || 'Long Audio Transcription'}
      </h1>
      <p className="text-gray-600 dark:text-gray-400">
        {t('transcribe_desc') || 'Transcribe recordings up to 25MB (~15-20 min) with Whisper Large V3. Supported languages in this workflow: Bengali, Hindi, and English.'}
      </p>

      {/* Upload & Config */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-4">
        {/* In-app recording */}
        <div className="flex items-center gap-3 flex-wrap">
          <button
            onClick={recorder.isRecording ? recorder.stopRecording : recorder.startRecording}
            className={`px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 ${
              recorder.isRecording
                ? 'bg-red-600 text-white hover:bg-red-700 animate-pulse'
                : 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400 hover:bg-blue-200'
            }`}
          >
            {recorder.isRecording ? `⏹ ${t('transcribe_stop')} (${recorder.duration}s)` : `🎙️ ${t('transcribe_record')}`}
          </button>
          {recorder.audioFile && !recorder.isRecording && (
            <span className="text-xs text-green-600 dark:text-green-400 flex items-center gap-1">
              ✓ {t('transcribe_recording_ready')} ({recorder.duration}s)
              <button onClick={recorder.clearRecording} className="ml-1 text-gray-400 hover:text-red-500">×</button>
            </span>
          )}
          {recorder.error && <span className="text-xs text-red-500">{recorder.error}</span>}
          <span className="text-xs text-gray-400">{t('prescription_or_upload')}</span>
        </div>

        {/* File upload */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            {t('transcribe_audio_file')}
          </label>
          <input
            ref={fileRef}
            type="file"
            accept="audio/*"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:bg-blue-50 file:text-blue-600 hover:file:bg-blue-100 dark:file:bg-blue-900/30 dark:file:text-blue-400"
          />
          {file && (
            <p className="mt-1 text-xs text-gray-500">
              {file.name} — {(file.size / (1024 * 1024)).toFixed(1)} MB
            </p>
          )}
        </div>

        {/* Options */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">{t('transcribe_language')}</label>
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value as SupportedTranscriptionLanguage)}
            className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
          >
            {LANGUAGES.map(l => <option key={l.code} value={l.code}>{t(l.labelKey)}</option>)}
          </select>
        </div>

        {/* Diarization controls */}
        <div className="flex items-center gap-4 flex-wrap">
          <label className="flex items-center gap-2 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={withDiarization}
              onChange={(e) => setWithDiarization(e.target.checked)}
              className="rounded border-gray-300 dark:border-gray-600 text-blue-600"
            />
            <span className="text-sm text-gray-700 dark:text-gray-300">
              {t('transcribe_speaker_labels') || 'Speaker labels (diarization)'}
            </span>
          </label>
          {withDiarization && (
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-600 dark:text-gray-400">{t('transcribe_num_speakers') || 'Speakers:'}</span>
              <select
                value={numSpeakers}
                onChange={(e) => setNumSpeakers(Number(e.target.value))}
                className="rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm"
              >
                {[2, 3, 4, 5].map(n => <option key={n} value={n}>{n}</option>)}
              </select>
            </div>
          )}
        </div>

        <button
          onClick={handleTranscribe}
          disabled={(!file && !recorder.audioFile) || loading}
          className="w-full sm:w-auto px-6 py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
              {t('transcribe_processing') || 'Processing (may take a few minutes)...'}
            </>
          ) : (
            t('transcribe_start') || 'Start Transcription'
          )}
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4">
          <p className="text-red-700 dark:text-red-400">{error}</p>
        </div>
      )}

      {result?.warnings && result.warnings.length > 0 && (
        <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-4">
          <p className="text-amber-700 dark:text-amber-300 text-sm break-words">{result.warnings.join(', ')}</p>
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              {t('transcribe_result') || 'Transcription Result'}
            </h2>
            <div className="flex items-center gap-2">
              <span className="text-xs px-2 py-1 rounded-full bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400">
                {result.engine}
              </span>
              <button
                onClick={copyTranscript}
                className="text-xs px-3 py-1 rounded-lg bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600"
              >
                {t('copy') || 'Copy'}
              </button>
            </div>
          </div>

          {/* Diarized segments */}
          {result.segments && result.segments.length > 0 ? (
            <div className="space-y-2 max-h-[500px] overflow-y-auto">
              {result.segments.map((seg: TranscriptSegment, i: number) => (
                <div key={i} className="flex gap-3 text-sm">
                  <div className="shrink-0 w-24 text-right">
                    <span className="inline-block px-2 py-0.5 rounded bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400 text-xs font-medium">
                      {seg.speaker}
                    </span>
                    {seg.start !== null && (
                      <span className="block text-xs text-gray-400 mt-0.5">
                        {formatTime(seg.start)}
                      </span>
                    )}
                  </div>
                  <p className="text-gray-800 dark:text-gray-200 flex-1">{seg.text}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="bg-gray-50 dark:bg-gray-900 rounded-lg p-4 max-h-[500px] overflow-y-auto">
              <p className="text-gray-800 dark:text-gray-200 whitespace-pre-wrap text-sm">
                {result.transcript}
              </p>
            </div>
          )}

          {result.detected_language && result.detected_language !== 'unknown' && (
            <p className="text-xs text-gray-500">
              {t('transcribe_detected_language')} {result.detected_language}
            </p>
          )}
        </div>
      )}

      {/* Actions: Translate + Send to Workflow */}
      {result && result.transcript && (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-5">
          {/* Translate to English */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wider">
              {t('transcribe_translate_label') || 'Translate'}
            </h3>
            <button
              onClick={handleTranslateToEnglish}
              disabled={translating}
              className="px-5 py-2.5 bg-purple-600 text-white rounded-lg text-sm font-medium hover:bg-purple-700 disabled:opacity-50 flex items-center gap-2"
            >
              {translating ? (
                <>
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
                  {t('translating') || 'Translating...'}
                </>
              ) : (
                t('transcribe_translate_en') || 'Translate to English'
              )}
            </button>

            {englishText && (
              <div className="bg-purple-50 dark:bg-purple-900/20 border border-purple-200 dark:border-purple-800 rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-semibold text-purple-700 dark:text-purple-400 uppercase tracking-wider">{t('transcribe_english_translation')}</span>
                  <button
                    onClick={() => navigator.clipboard.writeText(englishText)}
                    className="text-xs px-2 py-1 rounded bg-purple-100 dark:bg-purple-800 text-purple-600 dark:text-purple-300 hover:bg-purple-200"
                  >
                    {t('copy') || 'Copy'}
                  </button>
                </div>
                <p className="text-sm text-gray-800 dark:text-gray-200 whitespace-pre-wrap">{englishText}</p>
              </div>
            )}
          </div>

          {/* Send to Workflow */}
          <div className="border-t border-gray-200 dark:border-gray-700 pt-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wider">
              {t('transcribe_send_to') || 'Send to Workflow'}
            </h3>
            <p className="text-xs text-gray-500 dark:text-gray-400">
              {englishText
                ? t('transcribe_send_hint_english')
                : t('transcribe_send_hint_original')}
            </p>
            <div className="flex flex-wrap gap-2">
              <button onClick={() => sendToWorkflow('/prescription')} className="px-4 py-2 rounded-lg text-sm font-medium bg-teal-600 text-white hover:bg-teal-700 transition">
                {t('transcribe_to_prescription') || 'Prescription'}
              </button>
              <button onClick={() => sendToWorkflow('/survey')} className="px-4 py-2 rounded-lg text-sm font-medium bg-blue-600 text-white hover:bg-blue-700 transition">
                {t('transcribe_to_survey') || 'Survey'}
              </button>
              <button onClick={() => sendToWorkflow('/field-form')} className="px-4 py-2 rounded-lg text-sm font-medium bg-orange-600 text-white hover:bg-orange-700 transition">
                {t('transcribe_to_form') || 'Patient Form'}
              </button>
              <button onClick={() => sendToWorkflow('/survey?mode=feedback')} className="px-4 py-2 rounded-lg text-sm font-medium bg-amber-600 text-white hover:bg-amber-700 transition">
                {t('transcribe_to_feedback') || 'Feedback'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
