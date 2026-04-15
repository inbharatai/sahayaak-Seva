'use client';

import { useState, useRef, useCallback, useEffect } from 'react';
import { reportsAPI, voiceAPI } from '@/lib/api';
import { getAudioExtension, getBestMimeType, resolveRecordedMimeType } from '@/hooks/useAudioRecorder';
import { useTranslation } from '@/lib/i18n';
import { getSupportedTranscriptionLanguage } from '@/lib/transcription';
import { buildRecordedAudioDiagnostics, captureTrackSettings, getAudioCaptureConstraints, type AudioTrackSettingsSnapshot } from '@/lib/audioDiagnostics';
import type { ConversationResult } from '@/lib/types';

interface ConversationRecorderProps {
  childId?: number;
  motherId?: number;
  subjectName: string;
  onComplete?: (result: ConversationResult) => void;
}

export default function ConversationRecorder({
  childId,
  motherId,
  subjectName,
  onComplete,
}: ConversationRecorderProps) {
  const { t, locale } = useTranslation();
  const [recording, setRecording] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [result, setResult] = useState<ConversationResult | null>(null);
  const [error, setError] = useState('');
  const [expanded, setExpanded] = useState(false);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const trackSettingsRef = useRef<AudioTrackSettingsSnapshot | undefined>(undefined);
  const elapsedRef = useRef(0);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        mediaRecorderRef.current.stop();
      }
    };
  }, []);

  const formatTime = (seconds: number) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };

  const startRecording = useCallback(async () => {
    setError('');
    setResult(null);
    chunksRef.current = [];
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: getAudioCaptureConstraints() });
      trackSettingsRef.current = captureTrackSettings(stream);
      const mimeType = getBestMimeType();
      const mr = new MediaRecorder(stream, mimeType ? { mimeType } : {});
      mediaRecorderRef.current = mr;

      mr.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      mr.onstop = async () => {
        stream.getTracks().forEach(track => track.stop());
        if (timerRef.current) clearInterval(timerRef.current);

        const recordedMimeType = resolveRecordedMimeType(mr.mimeType, mimeType);
        const blob = new Blob(chunksRef.current, { type: recordedMimeType });
        if (blob.size < 1000) {
          setError(t('conversation.too_short'));
          setRecording(false);
          return;
        }

        const ext = getAudioExtension(recordedMimeType);
        const file = new File([blob], `conversation-${Date.now()}.${ext}`, { type: recordedMimeType });
        const audioDiagnostics = await buildRecordedAudioDiagnostics({
          blob,
          mimeType: recordedMimeType,
          durationSeconds: elapsedRef.current,
          trackSettings: trackSettingsRef.current,
        });
        setProcessing(true);
        setRecording(false);

        try {
          const res = await voiceAPI.conversation(file, {
            child_id: childId,
            mother_id: motherId,
            target_language: locale,
            language: getSupportedTranscriptionLanguage(locale),
            translate_to_english: true,
            audio_metadata: audioDiagnostics,
          });
          setResult(res);
          onComplete?.(res);
        } catch (err: unknown) {
          setError(err instanceof Error ? err.message : t('conversation.failed'));
        }
        setProcessing(false);
      };

      mr.start(1000); // collect chunks every second
      setRecording(true);
      setElapsed(0);
      elapsedRef.current = 0;
      timerRef.current = setInterval(() => {
        elapsedRef.current += 1;
        setElapsed(elapsedRef.current);
      }, 1000);
    } catch {
      setError(t('conversation.mic_denied'));
    }
  }, [childId, motherId, locale, t, onComplete]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
  }, []);

  const saveReviewedConversation = useCallback(async () => {
    if (!result) return;
    setProcessing(true);
    setError('');
    try {
      const report = await reportsAPI.createReport({
        report_type: 'conversation',
        title: `Field Conversation — ${subjectName} (${result.detected_language_name})`,
        content: JSON.stringify({
          type: 'conversation',
          transcript: result.transcript,
          raw_transcript: result.raw_transcript,
          normalized_transcript: result.normalized_transcript,
          summary: result.summary,
          detected_language: result.detected_language,
          warnings: result.warnings || [],
          audio_diagnostics: result.audio_diagnostics || null,
          trace_id: result.trace_id,
          reviewed_manually: true,
        }),
        children_count: childId ? 1 : 0,
        mothers_count: motherId ? 1 : 0,
        visits_count: 1,
        worker_name: '',
        report_date: new Date().toISOString().split('T')[0],
      });
      const updated = { ...result, report_id: report.id, requires_review: false, save_allowed: true };
      setResult(updated);
      onComplete?.(updated);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t('conversation.failed'));
    } finally {
      setProcessing(false);
    }
  }, [childId, motherId, onComplete, result, subjectName, t]);

  return (
    <div className="mt-3">
      {/* Record Button */}
      {!recording && !processing && !result && (
        <button
          onClick={startRecording}
          className="flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-red-500 to-red-600 text-white rounded-xl text-sm font-semibold hover:from-red-600 hover:to-red-700 shadow-sm transition-all min-h-[44px]"
        >
          <span className="h-3 w-3 rounded-full bg-white animate-pulse" />
          {t('conversation.record')} — {subjectName}
        </button>
      )}

      {/* Recording UI */}
      {recording && (
        <div className="flex items-center gap-3 bg-red-50 border-2 border-red-300 rounded-xl px-4 py-3 animate-pulse-subtle">
          <span className="h-4 w-4 rounded-full bg-red-500 animate-pulse" />
          <div className="flex-1">
            <p className="text-sm font-semibold text-red-800">{t('conversation.recording')}</p>
            <p className="text-xs text-red-600">{formatTime(elapsed)} — {subjectName}</p>
          </div>
          <button
            onClick={stopRecording}
            className="px-4 py-2 bg-red-600 text-white rounded-lg text-sm font-semibold hover:bg-red-700 min-h-[44px]"
          >
            {t('conversation.stop')}
          </button>
        </div>
      )}

      {/* Processing UI */}
      {processing && (
        <div className="flex items-center gap-3 bg-blue-50 border border-blue-200 rounded-xl px-4 py-4">
          <div className="animate-spin w-5 h-5 border-2 border-blue-500 border-t-transparent rounded-full" />
          <div>
            <p className="text-sm font-semibold text-blue-800">{t('conversation.processing')}</p>
            <p className="text-xs text-blue-600">{t('conversation.processing_desc')}</p>
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl px-4 py-3 mt-2">
          <p className="text-sm text-red-700">{error}</p>
          <button onClick={() => setError('')} className="text-xs text-red-500 underline mt-1">{t('conversation.try_again')}</button>
        </div>
      )}

      {/* Result */}
      {result && (
        <div className="mt-2 rounded-xl border-2 border-emerald-300 bg-emerald-50 overflow-hidden">
          <div className="px-4 py-3 bg-emerald-100 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="text-lg">🎙️</span>
              <span className="font-bold text-sm text-emerald-900">{t('conversation.result_title')}</span>
              <span className="px-2 py-0.5 bg-emerald-200 text-emerald-800 rounded-full text-xs font-medium">
                {result.detected_language_name}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => { setResult(null); setError(''); }}
                className="text-xs text-emerald-700 hover:underline"
              >
                {t('conversation.new_recording')}
              </button>
            </div>
          </div>

          <div className="p-4 space-y-3">
            {/* Summary */}
            <div>
              <p className="text-xs font-semibold text-emerald-800 uppercase tracking-wider mb-1">{t('conversation.summary')}</p>
              <p className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">{result.summary}</p>
            </div>

            {/* Transcript (expandable) */}
            <div>
              <button
                onClick={() => setExpanded(!expanded)}
                className="text-xs font-semibold text-emerald-700 hover:underline flex items-center gap-1"
              >
                {expanded ? '▼' : '▶'} {t('conversation.transcript')}
              </button>
              {expanded && (
                <div className="mt-2 bg-white rounded-lg border p-3">
                  <p className="text-sm text-gray-600 whitespace-pre-wrap leading-relaxed">{result.transcript}</p>
                </div>
              )}
            </div>

            {/* Report link */}
            {result.report_id && (
              <p className="text-xs text-emerald-600">
                {t('conversation.saved_to_reports')} (#{result.report_id})
              </p>
            )}

            {result.requires_review && !result.report_id && (
              <div className="space-y-2">
                <p className="text-xs text-amber-700 whitespace-pre-wrap">{(result.warnings || []).join(', ')}</p>
                <button
                  onClick={saveReviewedConversation}
                  className="px-3 py-2 bg-amber-600 text-white rounded-lg text-xs font-semibold hover:bg-amber-700"
                >
                  Save Reviewed Conversation
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
