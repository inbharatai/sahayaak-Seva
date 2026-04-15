'use client';

import { useState, useRef, useEffect, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { voiceAPI, reportsAPI, translationAPI } from '@/lib/api';
import { buildUploadedAudioDiagnostics } from '@/lib/audioDiagnostics';
import { useTranslation } from '@/lib/i18n';
import { useAudioRecorder } from '@/hooks/useAudioRecorder';
import { getSupportedTranscriptionLanguage } from '@/lib/transcription';
import type { SurveyResult, SurveyQA, FeedbackResult, FeedbackPoint } from '@/lib/types';

type SurveyMode = 'survey' | 'feedback';
const MIN_AUDIO_BYTES = 1200;
const MIN_AUDIO_SECONDS = 2;

const SENTIMENT_COLORS: Record<string, string> = {
  positive: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
  negative: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400',
  neutral: 'bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300',
  mixed: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400',
};

function SurveyPageInner() {
  const { t, locale } = useTranslation();
  const searchParams = useSearchParams();
  const fileRef = useRef<HTMLInputElement>(null);

  // Mode from URL query param (?mode=feedback)
  const initialMode = (searchParams.get('mode') === 'feedback' ? 'feedback' : 'survey') as SurveyMode;
  const [mode, setMode] = useState<SurveyMode>(initialMode);

  // Shared state
  const [file, setFile] = useState<File | null>(null);
  const [context, setContext] = useState('');
  const [loading, setLoading] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [error, setError] = useState('');
  const [warning, setWarning] = useState('');
  const [saving, setSaving] = useState(false);
  const [savedId, setSavedId] = useState<number | null>(null);
  const [translatedTranscript, setTranslatedTranscript] = useState('');
  const [translating, setTranslating] = useState(false);
  const recorder = useAudioRecorder();

  // Mode-specific results
  const [surveyResult, setSurveyResult] = useState<SurveyResult | null>(null);
  const [feedbackResult, setFeedbackResult] = useState<FeedbackResult | null>(null);

  const isFeedback = mode === 'feedback';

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

  // Reset results when mode changes
  function handleModeChange(newMode: SurveyMode) {
    setMode(newMode);
    setSurveyResult(null);
    setFeedbackResult(null);
    setSavedId(null);
    setError('');
    const url = new URL(window.location.href);
    if (newMode === 'feedback') url.searchParams.set('mode', 'feedback');
    else url.searchParams.delete('mode');
    window.history.replaceState({}, '', url.toString());
  }

  // Step 1: Transcribe audio
  async function handleTranscribe() {
    const audioFile = file || recorder.audioFile;
    if (!audioFile) return;
    setTranscribing(true);
    setError('');
    setWarning('');
    try {
      const audioMetadata = file ? await buildUploadedAudioDiagnostics(audioFile) : recorder.audioDiagnostics || undefined;
      if (audioFile.size < MIN_AUDIO_BYTES) {
        setError(t('errors.transcription_failed'));
        return;
      }
      if (
        audioMetadata?.captureSource === 'recorder' &&
        typeof audioMetadata.durationSeconds === 'number' &&
        audioMetadata.durationSeconds < MIN_AUDIO_SECONDS
      ) {
        setError(t('errors.transcription_failed'));
        return;
      }
      // Preserve spoken language (Bengali stays Bengali, mixed stays mixed).
      // User can translate on-demand via the "Translate to English" button below.
      // No language lock — Whisper auto-detects for better accuracy on code-switched audio.
      const res = await voiceAPI.transcribeLong(audioFile, {
        language: getSupportedTranscriptionLanguage(locale),
        mode: isFeedback ? 'feedback' : 'survey',
        translate_to_english: false,
        context: context || undefined,
        audio_metadata: audioMetadata,
      });
      setTranscript(res.transcript);
      setTranslatedTranscript('');
      recorder.clearRecording();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('errors.transcription_failed'));
    } finally {
      setTranscribing(false);
    }
  }

  async function handleTranslateToEnglish() {
    if (!transcript.trim()) return;
    setTranslating(true);
    try {
      const res = await translationAPI.translate(transcript, 'en');
      setTranslatedTranscript(res.translated_text);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('errors.translation_failed'));
    } finally {
      setTranslating(false);
    }
  }

  // Step 2: Extract structured data (mode-aware)
  async function handleExtract() {
    if (!transcript.trim()) return;
    setLoading(true);
    setError('');
    setWarning('');
    try {
      const res = await voiceAPI.extract(transcript, mode, context || undefined);
      if (res.requires_review && (res.validation_issues?.length ?? 0) > 0) {
        setWarning(res.validation_issues?.join('; ') || '');
      }
      if (isFeedback) {
        setFeedbackResult(res.extracted_data as unknown as FeedbackResult);
      } else {
        setSurveyResult(res.extracted_data as unknown as SurveyResult);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('errors.extraction_failed'));
    } finally {
      setLoading(false);
    }
  }

  // Survey field updaters
  function updateSurveyField<K extends keyof SurveyResult>(key: K, value: SurveyResult[K]) {
    if (surveyResult) setSurveyResult({ ...surveyResult, [key]: value });
  }

  function updateQA(index: number, field: keyof SurveyQA, value: string) {
    if (!surveyResult) return;
    const updated = [...surveyResult.questions_and_answers];
    updated[index] = { ...updated[index], [field]: value };
    setSurveyResult({ ...surveyResult, questions_and_answers: updated });
  }

  // Feedback field updaters
  function updateFeedbackField<K extends keyof FeedbackResult>(key: K, value: FeedbackResult[K]) {
    if (feedbackResult) setFeedbackResult({ ...feedbackResult, [key]: value });
  }

  function updateFeedbackPoint(index: number, field: keyof FeedbackPoint, value: string) {
    if (!feedbackResult) return;
    const updated = [...feedbackResult.feedback_points];
    updated[index] = { ...updated[index], [field]: value } as FeedbackPoint;
    setFeedbackResult({ ...feedbackResult, feedback_points: updated });
  }

  // Step 3: Save as report
  async function handleSave() {
    if (!surveyResult && !feedbackResult) return;
    setSaving(true);
    try {
      const title = isFeedback
        ? `Feedback — ${feedbackResult?.respondent_name || t('feedback_anonymous')} — ${feedbackResult?.overall_sentiment} — ${new Date().toLocaleDateString('en-IN')}`
        : `Survey — ${surveyResult?.respondent_name || 'Unknown'} — ${new Date().toLocaleDateString('en-IN')}`;

      const report = await reportsAPI.createReport({
        report_type: mode,
        title,
        content: JSON.stringify(isFeedback ? feedbackResult : surveyResult),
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
      {/* Mode Toggle */}
      <div className="flex gap-2">
        <button
          onClick={() => handleModeChange('survey')}
          className={`px-5 py-2.5 rounded-lg text-sm font-semibold transition ${
            !isFeedback
              ? 'bg-blue-600 text-white shadow-md'
              : 'bg-gray-100 text-gray-600 hover:bg-gray-200 dark:bg-gray-800 dark:text-gray-400'
          }`}
        >
          📝 {t('survey_mode_survey')}
        </button>
        <button
          onClick={() => handleModeChange('feedback')}
          className={`px-5 py-2.5 rounded-lg text-sm font-semibold transition ${
            isFeedback
              ? 'bg-purple-600 text-white shadow-md'
              : 'bg-gray-100 text-gray-600 hover:bg-gray-200 dark:bg-gray-800 dark:text-gray-400'
          }`}
        >
          💬 {t('survey_mode_feedback')}
        </button>
      </div>

      <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
        {isFeedback ? t('feedback_title') : t('survey_title')}
      </h1>
      <p className="text-gray-600 dark:text-gray-400">
        {isFeedback ? t('feedback_desc') : t('survey_desc')}
      </p>

      {/* Step 1: Upload & Transcribe */}
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <span className={`w-7 h-7 rounded-full ${isFeedback ? 'bg-purple-100 dark:bg-purple-900/40 text-purple-600 dark:text-purple-400' : 'bg-blue-100 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400'} text-sm flex items-center justify-center font-bold`}>1</span>
          {isFeedback ? t('feedback_step1') : t('survey_step1')}
        </h2>
        <div className="flex items-center gap-3 flex-wrap">
          {recorder.isRecording ? (
            <button onClick={recorder.stopRecording} className="px-4 py-2 bg-red-600 text-white rounded-lg text-sm font-medium hover:bg-red-700 flex items-center gap-2 animate-pulse">
              ⏹ {isFeedback ? t('feedback_stop_recording') : t('survey_stop')} ({recorder.duration}s)
            </button>
          ) : (
            <button onClick={recorder.startRecording} className={`px-4 py-2 ${isFeedback ? 'bg-purple-600 hover:bg-purple-700' : 'bg-blue-600 hover:bg-blue-700'} text-white rounded-lg text-sm font-medium flex items-center gap-2`}>
              🎙️ {isFeedback ? t('feedback_record') : t('survey_record')}
            </button>
          )}
          {recorder.audioFile && !recorder.isRecording && (
            <span className="text-xs text-green-600 dark:text-green-400">
              {isFeedback ? t('feedback_recording_ready') : t('survey_recording_ready')} ({recorder.duration}s)
            </span>
          )}
          {recorder.error && <span className="text-xs text-red-500">{recorder.error}</span>}
        </div>
        <div className="text-xs text-gray-400">{isFeedback ? t('feedback_or_upload') : t('survey_or')}</div>
        <input
          ref={fileRef}
          type="file"
          accept="audio/*"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          className={`block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 ${isFeedback ? 'file:bg-purple-50 file:text-purple-600 hover:file:bg-purple-100 dark:file:bg-purple-900/30 dark:file:text-purple-400' : 'file:bg-blue-50 file:text-blue-600 hover:file:bg-blue-100 dark:file:bg-blue-900/30 dark:file:text-blue-400'}`}
        />
        <textarea
          value={context}
          onChange={(e) => setContext(e.target.value)}
          placeholder={isFeedback ? t('feedback_context') : t('survey_context')}
          rows={2}
          className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm"
        />
        <button
          onClick={handleTranscribe}
          disabled={(!file && !recorder.audioFile) || transcribing}
          className={`px-5 py-2 ${isFeedback ? 'bg-purple-600 hover:bg-purple-700' : 'bg-blue-600 hover:bg-blue-700'} text-white rounded-lg text-sm font-medium disabled:opacity-50`}
        >
          {transcribing ? t('common.loading') : (isFeedback ? t('feedback_transcribe') : t('survey_extract').replace('Survey', 'Audio'))}
        </button>
      </div>

      {/* Step 2: Transcript (editable) */}
      {transcript && (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <span className={`w-7 h-7 rounded-full ${isFeedback ? 'bg-purple-100 dark:bg-purple-900/40 text-purple-600 dark:text-purple-400' : 'bg-blue-100 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400'} text-sm flex items-center justify-center font-bold`}>2</span>
            {isFeedback ? t('feedback_step2') : t('survey_step2')}
          </h2>
          <textarea
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            rows={8}
            className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm font-mono"
          />
          <div className="flex items-center gap-3">
            <button
              onClick={handleTranslateToEnglish}
              disabled={translating || !transcript.trim()}
              className="text-sm px-4 py-1.5 bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-400 rounded-lg hover:bg-indigo-200 disabled:opacity-50"
            >
              {translating ? t('common.loading') : (isFeedback ? t('feedback_translate') : t('survey_translate'))}
            </button>
          </div>
          {translatedTranscript && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-3 bg-gray-50 dark:bg-gray-900 rounded-lg">
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">{t('feedback_original')}</label>
                <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{transcript}</p>
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">{isFeedback ? t('feedback_english') : t('survey_english')}</label>
                <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{translatedTranscript}</p>
              </div>
            </div>
          )}
          <button
            onClick={handleExtract}
            disabled={loading || !transcript.trim()}
            className="px-5 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700 disabled:opacity-50"
          >
            {loading ? t('common.loading') : (isFeedback ? t('feedback_extract') : t('survey_extract'))}
          </button>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4">
          <p className="text-red-700 dark:text-red-400">{error}</p>
        </div>
      )}

      {warning && !error && (
        <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-4">
          <p className="text-amber-700 dark:text-amber-300">{warning}</p>
        </div>
      )}

      {/* Step 3: Survey Results */}
      {!isFeedback && surveyResult && (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-5">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <span className="w-7 h-7 rounded-full bg-blue-100 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400 text-sm flex items-center justify-center font-bold">3</span>
            {t('survey_step3')}
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('survey_respondent')}</label>
              <input value={surveyResult.respondent_name || ''} onChange={(e) => updateSurveyField('respondent_name', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('common.age')}</label>
              <input value={surveyResult.respondent_age || ''} onChange={(e) => updateSurveyField('respondent_age', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('survey_location')}</label>
              <input value={surveyResult.location || ''} onChange={(e) => updateSurveyField('location', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm" />
            </div>
          </div>
          {surveyResult.questions_and_answers?.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">{t('survey_qa')}</h3>
              <div className="space-y-3">
                {surveyResult.questions_and_answers.map((qa, i) => (
                  <div key={i} className="grid grid-cols-1 sm:grid-cols-2 gap-2 p-3 bg-gray-50 dark:bg-gray-900 rounded-lg">
                    <div>
                      <label className="block text-xs text-gray-500 mb-0.5">Q{i + 1}</label>
                      <input value={qa.question} onChange={(e) => updateQA(i, 'question', e.target.value)}
                        className="w-full rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm" />
                    </div>
                    <div>
                      <label className="block text-xs text-gray-500 mb-0.5">A{i + 1}</label>
                      <input value={qa.answer} onChange={(e) => updateQA(i, 'answer', e.target.value)}
                        className="w-full rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm" />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
          {surveyResult.key_findings?.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">{t('survey_key_findings')}</h3>
              <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                {surveyResult.key_findings.map((f, i) => <li key={i}>{f}</li>)}
              </ul>
            </div>
          )}
          {surveyResult.summary && (
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('survey_summary')}</label>
              <textarea value={surveyResult.summary} onChange={(e) => updateSurveyField('summary', e.target.value)} rows={3}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm" />
            </div>
          )}
          <div className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={surveyResult.follow_up_needed || false}
              onChange={(e) => updateSurveyField('follow_up_needed', e.target.checked)} className="rounded" />
            <span className="text-gray-700 dark:text-gray-300">{t('survey_follow_up')}</span>
          </div>
          <div className="flex items-center gap-4">
            <button onClick={handleSave} disabled={saving || savedId !== null}
              className="px-6 py-2 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 disabled:opacity-50">
              {saving ? t('common.saving') : savedId ? t('common.save') : t('survey_save')}
            </button>
            {savedId && <span className="text-sm text-green-600 dark:text-green-400">Saved as Report #{savedId}</span>}
          </div>
        </div>
      )}

      {/* Step 3: Feedback Results */}
      {isFeedback && feedbackResult && (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow p-6 space-y-5">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <span className="w-7 h-7 rounded-full bg-purple-100 dark:bg-purple-900/40 text-purple-600 dark:text-purple-400 text-sm flex items-center justify-center font-bold">3</span>
            {t('feedback_analysis')}
          </h2>
          <div className="flex items-center gap-4 flex-wrap">
            <span className={`px-4 py-2 rounded-full text-sm font-semibold ${SENTIMENT_COLORS[feedbackResult.overall_sentiment] || SENTIMENT_COLORS.neutral}`}>
              {feedbackResult.overall_sentiment?.toUpperCase()}
            </span>
            <span className="text-sm text-gray-500">{t('feedback_urgency')} <span className="font-medium">{feedbackResult.urgency}</span></span>
            {feedbackResult.requires_escalation && (
              <span className="px-3 py-1 rounded-full bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400 text-xs font-bold animate-pulse">{t('feedback_escalation')}</span>
            )}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('feedback_respondent')}</label>
              <input value={feedbackResult.respondent_name || ''} onChange={(e) => updateFeedbackField('respondent_name', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('feedback_facility')}</label>
              <input value={feedbackResult.facility_or_service || ''} onChange={(e) => updateFeedbackField('facility_or_service', e.target.value)}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm" />
            </div>
          </div>
          {feedbackResult.feedback_points?.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">{t('feedback_points')}</h3>
              <div className="space-y-2">
                {feedbackResult.feedback_points.map((fp, i) => (
                  <div key={i} className="flex items-center gap-3 p-3 bg-gray-50 dark:bg-gray-900 rounded-lg">
                    <select value={fp.sentiment} onChange={(e) => updateFeedbackPoint(i, 'sentiment', e.target.value)}
                      className="rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-xs">
                      <option value="positive">{t('feedback_positive')}</option>
                      <option value="negative">{t('feedback_negative')}</option>
                      <option value="neutral">{t('feedback_neutral')}</option>
                    </select>
                    <input value={fp.topic || ''} onChange={(e) => updateFeedbackPoint(i, 'topic', e.target.value)} placeholder={t('feedback_topic')}
                      className="flex-1 rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm" />
                    <input value={fp.detail || ''} onChange={(e) => updateFeedbackPoint(i, 'detail', e.target.value)} placeholder={t('feedback_detail')}
                      className="flex-[2] rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-2 py-1 text-sm" />
                  </div>
                ))}
              </div>
            </div>
          )}
          {feedbackResult.complaints?.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-red-600 dark:text-red-400 mb-1">{t('feedback_complaints')}</h3>
              <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                {feedbackResult.complaints.map((c, i) => <li key={i}>{c}</li>)}
              </ul>
            </div>
          )}
          {feedbackResult.compliments?.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-green-600 dark:text-green-400 mb-1">{t('feedback_compliments')}</h3>
              <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                {feedbackResult.compliments.map((c, i) => <li key={i}>{c}</li>)}
              </ul>
            </div>
          )}
          {feedbackResult.suggestions?.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-blue-600 dark:text-blue-400 mb-1">{t('feedback_suggestions')}</h3>
              <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                {feedbackResult.suggestions.map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>
          )}
          {feedbackResult.impact_stories && feedbackResult.impact_stories.length > 0 && (
            <div className={`p-4 rounded-lg border ${(feedbackResult.impact_score ?? 0) >= 70 ? 'border-yellow-400 bg-yellow-50 dark:bg-yellow-900/20' : 'border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900'}`}>
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-semibold text-yellow-700 dark:text-yellow-300 flex items-center gap-1">
                  {(feedbackResult.impact_score ?? 0) >= 70 && <span>⭐</span>}
                  {t('feedback_impact_stories')}
                  {feedbackResult.impact_score !== undefined && (
                    <span className="ml-2 text-xs font-normal text-gray-500">{t('feedback_score')} {feedbackResult.impact_score}/100</span>
                  )}
                </h3>
                <button onClick={() => { navigator.clipboard.writeText(feedbackResult.impact_stories!.join('\n\n')); }}
                  className="text-xs px-3 py-1 bg-yellow-100 dark:bg-yellow-800 text-yellow-700 dark:text-yellow-300 rounded-md hover:bg-yellow-200 dark:hover:bg-yellow-700">
                  {t('feedback_copy_report')}
                </button>
              </div>
              <ul className="space-y-2">
                {feedbackResult.impact_stories.map((story, i) => (
                  <li key={i} className="text-sm text-gray-700 dark:text-gray-300 pl-4 border-l-2 border-yellow-400">&ldquo;{story}&rdquo;</li>
                ))}
              </ul>
            </div>
          )}
          {feedbackResult.summary && (
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">{t('feedback_summary')}</label>
              <textarea value={feedbackResult.summary} onChange={(e) => updateFeedbackField('summary', e.target.value)} rows={3}
                className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 px-3 py-2 text-sm" />
            </div>
          )}
          <div className="flex items-center gap-4">
            <button onClick={handleSave} disabled={saving || savedId !== null}
              className="px-6 py-2 bg-purple-600 text-white rounded-lg font-medium hover:bg-purple-700 disabled:opacity-50">
              {saving ? t('common.saving') : savedId ? t('common.save') : t('feedback_save')}
            </button>
            {savedId && <span className="text-sm text-green-600 dark:text-green-400">Saved as Report #{savedId}</span>}
          </div>
        </div>
      )}
    </div>
  );
}

export default function SurveyPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center h-64"><div className="animate-spin w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full" /></div>}>
      <SurveyPageInner />
    </Suspense>
  );
}
