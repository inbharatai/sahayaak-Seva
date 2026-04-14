export interface AudioTrackSettingsSnapshot {
  sampleRate?: number;
  channelCount?: number;
  echoCancellation?: boolean;
  noiseSuppression?: boolean;
  autoGainControl?: boolean;
  latency?: number;
}

export interface AudioCaptureDiagnostics {
  captureSource: 'recorder' | 'upload';
  browser: string;
  os: string;
  isMobile: boolean;
  isIOS: boolean;
  isAndroid: boolean;
  userAgent: string;
  mediaRecorderSupported: boolean;
  mimeType: string;
  byteSize: number;
  durationSeconds?: number;
  trackSettings?: AudioTrackSettingsSnapshot;
}

function detectBrowser(userAgent: string): string {
  if (/edg\//i.test(userAgent)) return 'Edge';
  if (/crios\//i.test(userAgent)) return 'Chrome iOS';
  if (/chrome\//i.test(userAgent) && !/edg\//i.test(userAgent)) return 'Chrome';
  if (/fxios\//i.test(userAgent)) return 'Firefox iOS';
  if (/firefox\//i.test(userAgent)) return 'Firefox';
  if (/safari\//i.test(userAgent) && !/chrome\//i.test(userAgent) && !/crios\//i.test(userAgent)) return 'Safari';
  return 'Unknown';
}

function detectOs(userAgent: string): { os: string; isIOS: boolean; isAndroid: boolean; isMobile: boolean } {
  const lower = userAgent.toLowerCase();
  const isIOS = /iphone|ipad|ipod/.test(lower);
  const isAndroid = /android/.test(lower);
  const isMobile = isIOS || isAndroid || /mobile/.test(lower);

  if (isIOS) return { os: 'iOS', isIOS, isAndroid, isMobile };
  if (isAndroid) return { os: 'Android', isIOS, isAndroid, isMobile };
  if (/windows/.test(lower)) return { os: 'Windows', isIOS, isAndroid, isMobile };
  if (/mac os/.test(lower) || /macintosh/.test(lower)) return { os: 'macOS', isIOS, isAndroid, isMobile };
  if (/linux/.test(lower)) return { os: 'Linux', isIOS, isAndroid, isMobile };
  return { os: 'Unknown', isIOS, isAndroid, isMobile };
}

export function getAudioCaptureConstraints(): MediaTrackConstraints {
  return {
    channelCount: { ideal: 1 },
    echoCancellation: { ideal: true },
    noiseSuppression: { ideal: true },
    autoGainControl: { ideal: true },
    sampleRate: { ideal: 48000 },
  };
}

export function captureTrackSettings(stream: MediaStream | null | undefined): AudioTrackSettingsSnapshot | undefined {
  const track = stream?.getAudioTracks?.()[0];
  if (!track) return undefined;
  const settings = track.getSettings?.();
  if (!settings) return undefined;
  const extendedSettings = settings as MediaTrackSettings & { latency?: number };

  return {
    sampleRate: typeof settings.sampleRate === 'number' ? settings.sampleRate : undefined,
    channelCount: typeof settings.channelCount === 'number' ? settings.channelCount : undefined,
    echoCancellation: typeof settings.echoCancellation === 'boolean' ? settings.echoCancellation : undefined,
    noiseSuppression: typeof settings.noiseSuppression === 'boolean' ? settings.noiseSuppression : undefined,
    autoGainControl: typeof settings.autoGainControl === 'boolean' ? settings.autoGainControl : undefined,
    latency: typeof extendedSettings.latency === 'number' ? extendedSettings.latency : undefined,
  };
}

function getBaseDiagnostics() {
  const userAgent = typeof navigator !== 'undefined' ? navigator.userAgent : '';
  const browser = detectBrowser(userAgent);
  const osInfo = detectOs(userAgent);
  return {
    browser,
    os: osInfo.os,
    isMobile: osInfo.isMobile,
    isIOS: osInfo.isIOS,
    isAndroid: osInfo.isAndroid,
    userAgent,
    mediaRecorderSupported: typeof MediaRecorder !== 'undefined',
  };
}

export async function buildRecordedAudioDiagnostics(params: {
  blob: Blob;
  mimeType: string;
  durationSeconds: number;
  trackSettings?: AudioTrackSettingsSnapshot;
}): Promise<AudioCaptureDiagnostics> {
  return {
    captureSource: 'recorder',
    ...getBaseDiagnostics(),
    mimeType: params.mimeType,
    byteSize: params.blob.size,
    durationSeconds: params.durationSeconds,
    trackSettings: params.trackSettings,
  };
}

export async function buildUploadedAudioDiagnostics(file: File): Promise<AudioCaptureDiagnostics> {
  return {
    captureSource: 'upload',
    ...getBaseDiagnostics(),
    mimeType: file.type || 'application/octet-stream',
    byteSize: file.size,
  };
}