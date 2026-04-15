import { useState, useRef, useCallback } from 'react';
import { buildRecordedAudioDiagnostics, captureTrackSettings, getAudioCaptureConstraints, type AudioCaptureDiagnostics, type AudioTrackSettingsSnapshot } from '@/lib/audioDiagnostics';

export interface AudioRecorderState {
  isRecording: boolean;
  duration: number;
  audioBlob: Blob | null;
  audioFile: File | null;
  audioDiagnostics: AudioCaptureDiagnostics | null;
  error: string | null;
  startRecording: () => Promise<void>;
  stopRecording: () => void;
  clearRecording: () => void;
}

const DEFAULT_MIME_CANDIDATES = [
  'audio/webm;codecs=opus',
  'audio/webm',
  'audio/mp4',
  'audio/ogg;codecs=opus',
  '',
];

const IOS_MIME_CANDIDATES = [
  'audio/mp4',
  'audio/webm;codecs=opus',
  'audio/webm',
  'audio/ogg;codecs=opus',
  '',
];

function isIOSDevice(): boolean {
  if (typeof navigator === 'undefined') return false;
  return /iphone|ipad|ipod/i.test(navigator.userAgent);
}

function getMimeCandidates(): string[] {
  return isIOSDevice() ? IOS_MIME_CANDIDATES : DEFAULT_MIME_CANDIDATES;
}

export function getBestMimeType(): string {
  if (typeof MediaRecorder === 'undefined') return '';
  return getMimeCandidates().find((m) => !m || MediaRecorder.isTypeSupported(m)) ?? '';
}

export function resolveRecordedMimeType(recordedMimeType: string, requestedMimeType?: string): string {
  return recordedMimeType || requestedMimeType || getBestMimeType() || (isIOSDevice() ? 'audio/mp4' : 'audio/webm');
}

export function getAudioExtension(mimeType: string): string {
  if (mimeType.includes('webm')) return 'webm';
  if (mimeType.includes('mp4')) return 'm4a';
  if (mimeType.includes('ogg')) return 'ogg';
  return 'webm';
}

export function useAudioRecorder(): AudioRecorderState {
  const [isRecording, setIsRecording] = useState(false);
  const [duration, setDuration] = useState(0);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [audioDiagnostics, setAudioDiagnostics] = useState<AudioCaptureDiagnostics | null>(null);
  const [error, setError] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const startTimeRef = useRef<number>(0);
  const trackSettingsRef = useRef<AudioTrackSettingsSnapshot | undefined>(undefined);

  const startRecording = useCallback(async () => {
    setError(null);
    setAudioBlob(null);
    setAudioFile(null);
    setAudioDiagnostics(null);
    setDuration(0);
    chunksRef.current = [];

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: getAudioCaptureConstraints() });
      trackSettingsRef.current = captureTrackSettings(stream);
      const bestMime = getBestMimeType();
      const recorder = new MediaRecorder(stream, bestMime ? { mimeType: bestMime } : {});

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      recorder.onstop = async () => {
        const mt = resolveRecordedMimeType(recorder.mimeType, bestMime);
        const blob = new Blob(chunksRef.current, { type: mt });
        const ext = getAudioExtension(mt);
        const file = new File([blob], `recording-${Date.now()}.${ext}`, { type: mt });
        setAudioBlob(blob);
        setAudioFile(file);
        setAudioDiagnostics(await buildRecordedAudioDiagnostics({
          blob,
          mimeType: mt,
          durationSeconds: Math.floor((Date.now() - startTimeRef.current) / 1000),
          trackSettings: trackSettingsRef.current,
        }));
        stream.getTracks().forEach((t) => t.stop());
        if (timerRef.current) clearInterval(timerRef.current);
      };

      mediaRecorderRef.current = recorder;
      recorder.start(1000);
      startTimeRef.current = Date.now();
      setIsRecording(true);

      timerRef.current = setInterval(() => {
        setDuration(Math.floor((Date.now() - startTimeRef.current) / 1000));
      }, 500);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Microphone access denied');
    }
  }, []);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current?.state === 'recording') {
      mediaRecorderRef.current.stop();
    }
    setIsRecording(false);
    if (timerRef.current) clearInterval(timerRef.current);
  }, []);

  const clearRecording = useCallback(() => {
    setAudioBlob(null);
    setAudioFile(null);
    setAudioDiagnostics(null);
    setDuration(0);
    setError(null);
  }, []);

  return { isRecording, duration, audioBlob, audioFile, audioDiagnostics, error, startRecording, stopRecording, clearRecording };
}
