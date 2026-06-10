'use client';

import { useState, useRef, useCallback, useEffect } from 'react';
import { voiceAPI } from '@/lib/api';
import { getSupportedTranscriptionLanguage } from '@/lib/transcription';
import {
  getAudioExtension,
  getBestMimeType,
  resolveRecordedMimeType,
} from '@/hooks/useAudioRecorder';
import {
  buildRecordedAudioDiagnostics,
  buildUploadedAudioDiagnostics,
  captureTrackSettings,
  getAudioCaptureConstraints,
  type AudioCaptureDiagnostics,
  type AudioTrackSettingsSnapshot,
} from '@/lib/audioDiagnostics';
import { useTranslation } from '@/lib/i18n';

const MIN_AUDIO_BYTES = 1200;
const MIN_AUDIO_SECONDS = 2;
const BLOCKING_AUDIO_WARNINGS = new Set(['audio_too_short', 'low_sample_rate', 'audio_metadata_invalid']);

export interface VoiceFieldMap {
  [extractKey: string]: string; // maps extraction key → form field key
}

interface Props {
  /** Map from voice extraction keys to form field keys.
   *  E.g. { patient_name: 'name', patient_age: 'age_months', ... } */
  fieldMap: VoiceFieldMap;
  /** Callback that receives the extracted data, already mapped through fieldMap. */
  onExtracted: (fields: Record<string, string>) => void;
  /** Transcript text (set by parent if it wants to read it). */
  onTranscript?: (text: string) => void;
  /** If true, worker-profile fields (rha_name, rha_email, branch_name) are only
   *  filled when the form field is currently empty. */
  preserveWorkerFields?: boolean;
  /** Current form state, used to decide whether to overwrite worker fields. */
  formState?: Record<string, string>;
  /** UI locale for transcription language selection. */
  locale?: string;
  className?: string;
}

/** Convert Bengali digits ০-৯ and Hindi/Devanagari digits ०-९ to ASCII 0-9 */
function indicToAscii(s: string): string {
  return s
    .replace(/[০-৯]/g, (c) => String(c.charCodeAt(0) - 0x09e6))
    .replace(/[०-९]/g, (c) => String(c.charCodeAt(0) - 0x0966));
}

export default function VoiceFillButton({
  fieldMap,
  onExtracted,
  onTranscript,
  preserveWorkerFields = false,
  formState,
  locale,
  className = '',
}: Props) {
  const { t } = useTranslation();
  const fileRef = useRef<HTMLInputElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const requestedMimeTypeRef = useRef('');
  const chunksRef = useRef<Blob[]>([]);
  const trackSettingsRef = useRef<AudioTrackSettingsSnapshot | undefined>(undefined);
  const [audioDiagnostics, setAudioDiagnostics] = useState<AudioCaptureDiagnostics | null>(null);

  const [recording, setRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const [transcribing, setTranscribing] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [error, setError] = useState('');
  const [warning, setWarning] = useState('');
  const [transcript, setTranscript] = useState('');
  const [voiceFilled, setVoiceFilled] = useState(false);

  // ── Recording ──────────────────────────────────────────────────────────

  async function startRecording() {
    try {
      setWarning('');
      setError('');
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
      setError(t('field_form.mic_error') || 'Microphone error');
    }
  }

  function stopRecordingAndProcess() {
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

  // ── File upload ────────────────────────────────────────────────────────

  function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setWarning('');
    setError('');
    buildUploadedAudioDiagnostics(file).then(setAudioDiagnostics).catch(() => setAudioDiagnostics(null));
    void processAudio(file);
  }

  // ── Transcribe + Extract ───────────────────────────────────────────────

  const applyExtractedTranscript = useCallback(async (text: string) => {
    setExtracting(true);
    try {
      const extractResult = await voiceAPI.extract(text, 'patient_form');
      if (extractResult.validation_issues?.length) {
        setWarning(extractResult.validation_issues.join('; '));
      }
      const data = extractResult.extracted_data || {};

      const mapped: Record<string, string> = {};
      for (const [extractKey, formKey] of Object.entries(fieldMap)) {
        const val = data[extractKey];
        if (val !== null && val !== undefined) {
          const str = indicToAscii(String(val));
          if (preserveWorkerFields && formState) {
            // Worker-profile fields: only fill if the user hasn't already set them
            if (['rha_name', 'rha_email', 'branch_name'].includes(extractKey) && formState[formKey]) continue;
          }
          mapped[formKey] = str;
        }
      }
      onExtracted(mapped);
      setVoiceFilled(true);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : (t('field_form.process_error') || 'Processing error'));
    } finally {
      setExtracting(false);
    }
  }, [fieldMap, onExtracted, preserveWorkerFields, formState, t]);

  const splitWarnings = useCallback((warnings: string[] = []) => {
    const blocking = warnings.filter((w) => BLOCKING_AUDIO_WARNINGS.has(w));
    const advisory = warnings.filter((w) => !BLOCKING_AUDIO_WARNINGS.has(w));
    return { blocking, advisory };
  }, []);

  async function processAudio(file: File, metadataOverride?: AudioCaptureDiagnostics) {
    setError('');
    setWarning('');
    setTranscribing(true);

    try {
      const diagnostics = metadataOverride || audioDiagnostics || await buildUploadedAudioDiagnostics(file);
      if (file.size < MIN_AUDIO_BYTES) {
        setError(t('field_form.empty_transcript') || 'Audio too short');
        setTranscribing(false);
        return;
      }
      if (
        diagnostics.captureSource === 'recorder' &&
        typeof diagnostics.durationSeconds === 'number' &&
        diagnostics.durationSeconds < MIN_AUDIO_SECONDS
      ) {
        setError(t('field_form.empty_transcript') || 'Audio too short');
        setTranscribing(false);
        return;
      }

      const transcribeResult = await voiceAPI.transcribe(file, {
        language: getSupportedTranscriptionLanguage(locale),
        translate_to_english: true,
        context: 'patient_form',
        audio_metadata: diagnostics,
      });
      const text = transcribeResult.text || '';
      if (!text.trim()) {
        setError(t('field_form.empty_transcript') || 'No speech detected');
        setTranscribing(false);
        return;
      }
      setTranscript(text);
      onTranscript?.(text);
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
      setError(e instanceof Error ? e.message : (t('field_form.process_error') || 'Processing error'));
    } finally {
      setTranscribing(false);
      setExtracting(false);
    }
  }

  const formatTime = (s: number) => `${Math.floor(s / 60).toString().padStart(2, '0')}:${(s % 60).toString().padStart(2, '0')}`;

  return (
    <div className={`space-y-3 ${className}`}>
      {/* Record / Upload buttons */}
      <div className="flex flex-wrap gap-3 items-center">
        {!recording ? (
          <button
            onClick={startRecording}
            disabled={transcribing || extracting}
            className="px-4 py-2 bg-red-500 text-white rounded-lg text-sm font-semibold hover:bg-red-600 disabled:opacity-50 flex items-center gap-2"
          >
            <span className="text-base">🎙️</span> {t('field_form.record_voice') || 'Record Voice'}
          </button>
        ) : (
          <button
            onClick={() => void stopRecordingAndProcess()}
            className="px-4 py-2 bg-gray-800 text-white rounded-lg text-sm font-semibold hover:bg-gray-900 flex items-center gap-2 animate-pulse"
          >
            <span className="h-3 w-3 rounded-full bg-red-500 inline-block" />
            {t('field_form.stop_recording') || 'Stop'} ({formatTime(recordingTime)})
          </button>
        )}
        <span className="text-gray-400 text-sm">{t('field_form.or') || 'or'}</span>
        <button
          onClick={() => fileRef.current?.click()}
          disabled={transcribing || extracting || recording}
          className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50 disabled:opacity-50 dark:border-gray-600 dark:text-gray-300 dark:hover:bg-gray-700"
        >
          📁 {t('field_form.upload_audio') || 'Upload Audio'}
        </button>
        <input
          ref={fileRef}
          type="file"
          accept="audio/*"
          className="hidden"
          onChange={handleFileUpload}
        />
      </div>

      {/* Processing states */}
      {transcribing && (
        <div className="flex items-center gap-2 text-blue-600 text-sm">
          <div className="animate-spin w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full" />
          {t('field_form.transcribing') || 'Transcribing...'}
        </div>
      )}
      {extracting && (
        <div className="flex items-center gap-2 text-purple-600 text-sm">
          <div className="animate-spin w-4 h-4 border-2 border-purple-500 border-t-transparent rounded-full" />
          {t('field_form.extracting') || 'Extracting fields...'}
        </div>
      )}

      {/* Error / Warning */}
      {error && <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-2 text-sm">{error}</div>}
      {warning && !error && <div className="bg-amber-50 border border-amber-200 text-amber-700 rounded-lg p-2 text-sm">{warning}</div>}

      {/* Transcript preview */}
      {transcript && (
        <details className="text-sm">
          <summary className="cursor-pointer text-gray-600 dark:text-gray-300 font-medium">
            {t('field_form.show_transcript') || 'Show transcript'}
          </summary>
          <pre className="mt-2 p-3 bg-gray-50 dark:bg-gray-700 rounded-lg whitespace-pre-wrap text-gray-700 dark:text-gray-300 text-xs max-h-40 overflow-y-auto">
            {transcript}
          </pre>
        </details>
      )}

      {voiceFilled && (
        <div className="flex flex-wrap gap-4 text-xs text-gray-500">
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded border-2 border-green-400 bg-green-50 inline-block" />
            {t('field_form.confident') || 'Voice-filled'}
          </span>
        </div>
      )}
    </div>
  );
}