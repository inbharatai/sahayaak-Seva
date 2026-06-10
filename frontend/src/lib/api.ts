import type {
  GrowthResult,
  Visit, Report, Note, Reminder, DashboardStats,
  Alert, Document, Memory, ScreeningResult, QuickGuide,
  Task, EmailItem, EmailSummary, PendingAlert,
  TranscribeLongResult, ExtractResult, ExtractionMode,
  Patient, PatientFormData, PatientStats, PatientAlert, Prescription,
  PatientEncounter, EncounterFormData, PatientWithEncounterFormData,
  AnalyticsDashboard, PatientTrendPoint, AnalyticsVitals, WorkerPerformance,
  AudioCaptureDiagnostics, SurveySentimentAnalytics,
} from './types';

// ── API base URL resolution ──────────────────────────────────────────────────
// In production (non-localhost), a missing NEXT_PUBLIC_API_URL is a
// configuration error — we must not silently fall back to localhost.
// In development, falling back to localhost:8005 is fine.

const _rawApiUrl = process.env.NEXT_PUBLIC_API_URL || '';
const _isDev = typeof window !== 'undefined' &&
  (window.location.hostname === 'localhost' ||
   window.location.hostname === '127.0.0.1');

function resolveApiBase(raw: string): string {
  if (!raw && _isDev) return 'http://localhost:8005';
  if (!raw) return ''; // will be caught by diagnostic below

  // Upgrade http → https when the page is served over HTTPS (prevents
  // Android Chrome mixed-content blocks).  But never upgrade a URL that
  // points to localhost — that would break local dev.
  if (typeof window !== 'undefined' &&
      window.location.protocol === 'https:' &&
      raw.startsWith('http:') &&
      !raw.includes('localhost') &&
      !raw.includes('127.0.0.1')) {
    return raw.replace(/^http:/, 'https:');
  }
  return raw;
}

const API_BASE = resolveApiBase(_rawApiUrl);
const API_KEY = process.env.NEXT_PUBLIC_API_KEY || '';

/** True when the API URL is misconfigured (points to localhost in production). */
export const isApiMisconfigured = !API_BASE ||
  (typeof window !== 'undefined' &&
   !_isDev &&
   (API_BASE.includes('localhost') || API_BASE.includes('127.0.0.1')));

/** Human-readable diagnostic message when API is misconfigured. */
export const apiMisconfiguredMessage = !API_BASE
  ? 'Backend API URL is not configured. Set NEXT_PUBLIC_API_URL and rebuild.'
  : (isApiMisconfigured
    ? 'Backend unreachable: API URL points to localhost but this is a production build. Set NEXT_PUBLIC_API_URL to your backend URL and rebuild.'
    : '');

export function getApiBaseUrl() {
  return API_BASE;
}

const MAX_RETRIES = 2;
const RETRY_DELAY_MS = 800;
const REQUEST_TIMEOUT_MS = 15_000; // 15 s timeout for normal API calls
const UPLOAD_TIMEOUT_MS = 60_000;  // 60 s timeout for file uploads (voice, media)

function formatApiErrorDetail(detail: unknown): string {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map(formatApiErrorDetail).filter(Boolean).join('; ');
  }
  if (detail && typeof detail === 'object') {
    const record = detail as Record<string, unknown>;
    if (typeof record.msg === 'string') {
      const location = Array.isArray(record.loc)
        ? record.loc.map((part) => String(part)).join(' > ')
        : '';
      return location ? `${location}: ${record.msg}` : record.msg;
    }
    if (typeof record.detail === 'string') return record.detail;
    try {
      return JSON.stringify(detail);
    } catch {
      return 'API request failed';
    }
  }
  if (detail === null || detail === undefined) return '';
  return String(detail);
}

async function readApiError(res: Response): Promise<string> {
  const raw = await res.text().catch(() => '');
  if (!raw) return res.statusText || 'API request failed';

  try {
    const parsed = JSON.parse(raw) as { detail?: unknown };
    return formatApiErrorDetail(parsed.detail ?? parsed) || res.statusText || 'API request failed';
  } catch {
    return raw;
  }
}

async function request<T = unknown>(endpoint: string, options: RequestInit = {}): Promise<T> {
  if (!API_BASE) {
    throw new Error('Backend API URL is not configured. Set NEXT_PUBLIC_API_URL and rebuild.');
  }
  const url = `${API_BASE}${endpoint}`;
  const baseHeaders: Record<string, string> = {
    ...(API_KEY ? { 'x-api-key': API_KEY } : {}),
  };
  const timeoutMs = options.method && ['POST', 'PUT', 'DELETE'].includes(options.method)
    ? REQUEST_TIMEOUT_MS * 2 // longer timeout for writes
    : REQUEST_TIMEOUT_MS;

  let lastError: Error | null = null;
  for (let attempt = 0; attempt <= MAX_RETRIES; attempt++) {
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
      const res = await fetch(url, {
        headers: {
          'Content-Type': 'application/json',
          ...baseHeaders,
          ...(options.headers as Record<string, string>),
        },
        signal: controller.signal,
        ...options,
      });
      clearTimeout(timeoutId);
      if (!res.ok) {
        throw new Error(await readApiError(res));
      }
      return res.json() as Promise<T>;
    } catch (e: unknown) {
      lastError = e instanceof Error ? e : new Error(String(e));
      // Improve timeout vs configuration error messages
      if (lastError.name === 'AbortError') {
        lastError = new Error(`Backend did not respond within ${Math.round(timeoutMs / 1000)}s. The server may be starting up — please retry.`);
      } else if (lastError.message.includes('Failed to fetch') || lastError.message.includes('NetworkError')) {
        if (API_BASE.includes('localhost') || API_BASE.includes('127.0.0.1')) {
          lastError = new Error('Backend unreachable: API URL points to localhost. Set NEXT_PUBLIC_API_URL to your backend URL.');
        } else {
          lastError = new Error(`Backend unreachable at ${API_BASE}. Check your network connection and try again.`);
        }
      }
      // Don't retry client errors (4xx) or non-idempotent POST/PUT/DELETE
      const isClientError = lastError.message.includes('not found') || lastError.message.includes('Unauthorized');
      const isWrite = options.method && ['POST', 'PUT', 'DELETE'].includes(options.method);
      if (isClientError || isWrite || attempt === MAX_RETRIES) break;
      await new Promise(r => setTimeout(r, RETRY_DELAY_MS * (attempt + 1)));
    }
  }
  throw lastError!;
}

async function uploadFile<T = unknown>(endpoint: string, file: File, extraFields: Record<string, string> = {}): Promise<T> {
  if (!API_BASE) {
    throw new Error('Backend API URL is not configured. Set NEXT_PUBLIC_API_URL and rebuild.');
  }
  const url = `${API_BASE}${endpoint}`;
  const formData = new FormData();
  formData.append('file', file);
  Object.entries(extraFields).forEach(([k, v]) => formData.append(k, v));
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), UPLOAD_TIMEOUT_MS);
  try {
    const res = await fetch(url, {
      method: 'POST',
      body: formData,
      headers: API_KEY ? { 'x-api-key': API_KEY } : undefined,
      signal: controller.signal,
    });
    clearTimeout(timeoutId);
    if (!res.ok) {
      throw new Error(await readApiError(res));
    }
    return res.json() as Promise<T>;
  } catch (e: unknown) {
    clearTimeout(timeoutId);
    const err = e instanceof Error ? e : new Error(String(e));
    if (err.name === 'AbortError') {
      throw new Error(`Upload timed out after ${Math.round(UPLOAD_TIMEOUT_MS / 1000)}s. The file may be too large or the server is unresponsive.`);
    }
    if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
      if (API_BASE.includes('localhost') || API_BASE.includes('127.0.0.1')) {
        throw new Error('Backend unreachable: API URL points to localhost. Set NEXT_PUBLIC_API_URL to your backend URL.');
      }
      throw new Error(`Backend unreachable at ${API_BASE}. Check your network connection and try again.`);
    }
    throw err;
  }
}

// Chat
export const chatAPI = {
  send: (message: string, context?: string) =>
    request<{ response: string; tokens_used?: number }>('/api/chat/', { method: 'POST', body: JSON.stringify({ message, context }) }),
  getMemories: () => request<Memory[]>('/api/chat/memory'),
  saveMemory: (key: string, value: string, category?: string) =>
    request<Memory>('/api/chat/memory', { method: 'POST', body: JSON.stringify({ key, value, category }) }),
  deleteMemory: (id: number) => request(`/api/chat/memory/${id}`, { method: 'DELETE' }),
  searchMemory: (q: string, limit: number = 8) =>
    request<{ results: { text: string; score: number; metadata: Record<string, string> }[] }>(`/api/chat/memory/search?q=${encodeURIComponent(q)}&limit=${limit}`),
};

// Nutrition
export const nutritionAPI = {
  getAdvice: (category: string, vegetarian: boolean = false, language: string = 'en') =>
    request<{ advice: string }>('/api/nutrition/advice', { method: 'POST', body: JSON.stringify({ category, vegetarian, language }) }),
  categories: () => request('/api/nutrition/categories'),
  quickGuide: (category: string) => request<QuickGuide>(`/api/nutrition/quick-guide/${encodeURIComponent(category)}`),
};

// OCR / Scanner
export const scannerAPI = {
  scan: (file: File, category?: string) => uploadFile<Document>('/api/ocr/scan', file, { category: category || 'general' }),
  listDocuments: () => request<Document[]>('/api/ocr/documents'),
  getDocument: (id: number) => request<Document>(`/api/ocr/documents/${id}`),
  updateDocumentAnalysis: (id: number, analysis: Record<string, unknown>, reviewed = true, edited_fields: string[] = []) =>
    request<Document>(`/api/ocr/documents/${id}/analysis`, {
      method: 'PUT',
      body: JSON.stringify({ analysis, reviewed, edited_fields }),
    }),
  downloadDocument: async (id: number) => {
    const res = await fetch(`${API_BASE}/api/ocr/documents/${id}/download`, {
      headers: API_KEY ? { 'x-api-key': API_KEY } : undefined,
    });
    if (!res.ok) {
      throw new Error('Document download failed');
    }
    return res.blob();
  },
  deleteDocument: (id: number) => request(`/api/ocr/documents/${id}`, { method: 'DELETE' }),
  analyzeDocument: (id: number) => request<Document>(`/api/ocr/documents/${id}/analyze`, { method: 'POST' }),
  aiAssist: (action: string, text: string, prompt?: string) =>
    request<{ result: string }>('/api/ocr/ai-assist', { method: 'POST', body: JSON.stringify({ action, text, prompt }) }),
};

// Reports & Visits
export const reportsAPI = {
  listVisits: () => request<Visit[]>('/api/reports/visits'),
  createVisit: (data: Omit<Visit, 'id' | 'created_at'>) =>
    request<Visit>('/api/reports/visits', { method: 'POST', body: JSON.stringify(data) }),
  listReports: () => request<Report[]>('/api/reports/'),
  createReport: (data: Omit<Report, 'id' | 'created_at'>) =>
    request<Report>('/api/reports/', { method: 'POST', body: JSON.stringify(data) }),
  getReport: (id: number) => request<Report>(`/api/reports/${id}`),
  deleteVisit: (id: number) => request(`/api/reports/visits/${id}`, { method: 'DELETE' }),
  deleteReport: (id: number) => request(`/api/reports/${id}`, { method: 'DELETE' }),
  dashboardStats: () => request<DashboardStats>('/api/reports/dashboard/stats'),
  dailySummary: (date?: string, forceRefresh = false) => {
    const params = new URLSearchParams();
    if (date) params.set('target_date', date);
    if (forceRefresh) params.set('force_refresh', 'true');
    const qs = params.toString();
    return request<import('./types').DailySummary>(`/api/reports/daily-summary${qs ? `?${qs}` : ''}`);
  },
  surveyAnalytics: (fromDate?: string, toDate?: string) => {
    const params = new URLSearchParams();
    if (fromDate) params.set('from_date', fromDate);
    if (toDate) params.set('to_date', toDate);
    const qs = params.toString();
    return request<SurveySentimentAnalytics>(`/api/reports/survey-analytics${qs ? `?${qs}` : ''}`);
  },
  scheduleVisit: (data: { visit_type: string; mother_id?: number | null; child_id?: number | null; visit_date: string; notes?: string; worker_name?: string; location?: string }) =>
    request<Visit>('/api/reports/schedule-visit', { method: 'POST', body: JSON.stringify(data) }),
};

// Notes & Reminders
export const notesAPI = {
  list: () => request<Note[]>('/api/notes/'),
  create: (data: { title: string; content: string; category?: string; tags?: string }) =>
    request<Note>('/api/notes/', { method: 'POST', body: JSON.stringify(data) }),
  get: (id: number) => request<Note>(`/api/notes/${id}`),
  update: (id: number, data: { title: string; content: string; category?: string; tags?: string }) =>
    request<Note>(`/api/notes/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: number) => request(`/api/notes/${id}`, { method: 'DELETE' }),
  listReminders: () => request<Reminder[]>('/api/notes/reminders/all'),
  createReminder: (data: { title: string; description?: string; due_date: string; category?: string }) =>
    request<Reminder>('/api/notes/reminders', { method: 'POST', body: JSON.stringify(data) }),
  completeReminder: (id: number) =>
    request(`/api/notes/reminders/${id}/complete`, { method: 'PUT' }),
  deleteReminder: (id: number) =>
    request(`/api/notes/reminders/${id}`, { method: 'DELETE' }),
  pendingReminders: () => request<Reminder[]>('/api/notes/reminders/pending'),
};

// Voice
export const voiceAPI = {
  transcribe: (file: File, opts: { language?: string; translate_to_english?: boolean; context?: string; audio_metadata?: AudioCaptureDiagnostics } = {}) => {
    const fields: Record<string, string> = {};
    if (opts.language) fields.language = opts.language;
    if (opts.translate_to_english !== undefined) fields.translate_to_english = String(opts.translate_to_english);
    if (opts.context) fields.context = opts.context;
    if (opts.audio_metadata) fields.audio_metadata = JSON.stringify(opts.audio_metadata);
    return uploadFile<{
      text: string;
      raw_text?: string;
      normalized_text?: string;
      engine: string;
      detected_language?: string;
      requested_language?: string;
      translated_to_english?: boolean;
      translation_applied?: boolean;
      warnings?: string[];
      requires_review?: boolean;
      audio_diagnostics?: AudioCaptureDiagnostics;
      trace_id?: string;
      error?: string;
    }>('/api/voice/transcribe', file, fields);
  },
  ask: (file: File, opts: { language?: string; audio_metadata?: AudioCaptureDiagnostics } = {}) => {
    const fields: Record<string, string> = {};
    if (opts.language) fields.language = opts.language;
    if (opts.audio_metadata) fields.audio_metadata = JSON.stringify(opts.audio_metadata);
    return uploadFile<{ question?: string; answer: string; warnings?: string[]; audio_diagnostics?: AudioCaptureDiagnostics; trace_id?: string }>('/api/voice/ask', file, fields);
  },
  conversation: (file: File, opts: { child_id?: number; mother_id?: number; worker_name?: string; target_language?: string; language?: string; translate_to_english?: boolean; audio_metadata?: AudioCaptureDiagnostics } = {}) => {
    const fields: Record<string, string> = {};
    if (opts.child_id) fields.child_id = String(opts.child_id);
    if (opts.mother_id) fields.mother_id = String(opts.mother_id);
    if (opts.worker_name) fields.worker_name = opts.worker_name;
    if (opts.target_language) fields.target_language = opts.target_language;
    if (opts.language) fields.language = opts.language;
    if (opts.translate_to_english !== undefined) fields.translate_to_english = String(opts.translate_to_english);
    if (opts.audio_metadata) fields.audio_metadata = JSON.stringify(opts.audio_metadata);
    return uploadFile<import('./types').ConversationResult>('/api/voice/conversation', file, fields);
  },
  transcribeLong: (file: File, opts: { language?: string; translate_to_english?: boolean; with_diarization?: boolean; num_speakers?: number; mode?: string; context?: string; audio_metadata?: AudioCaptureDiagnostics } = {}) => {
    const fields: Record<string, string> = {};
    if (opts.language) fields.language = opts.language;
    if (opts.translate_to_english !== undefined) fields.translate_to_english = String(opts.translate_to_english);
    if (opts.with_diarization !== undefined) fields.with_diarization = String(opts.with_diarization);
    if (opts.num_speakers) fields.num_speakers = String(opts.num_speakers);
    if (opts.mode) fields.mode = opts.mode;
    if (opts.context) fields.context = opts.context;
    if (opts.audio_metadata) fields.audio_metadata = JSON.stringify(opts.audio_metadata);
    return uploadFile<TranscribeLongResult>('/api/voice/transcribe-long', file, fields);
  },
  extract: (transcript: string, mode: ExtractionMode, context?: string) =>
    request<ExtractResult>('/api/voice/extract', {
      method: 'POST',
      body: JSON.stringify({ transcript, mode, context }),
    }),
};

// Translation
export const translationAPI = {
  translate: (text: string, target_lang: string, source_lang?: string, quality_mode?: 'literal' | 'natural' | 'formal') =>
    request<{ translated_text: string; source_lang: string; target_lang: string }>('/api/translation/', {
      method: 'POST',
      body: JSON.stringify({ text, target_lang, source_lang: source_lang || 'auto', quality_mode: quality_mode || 'natural' })
    }),
  languages: () => request('/api/translation/languages'),
  batch: (entries: { key: string; text: string }[], target_lang: string, quality_mode?: string) =>
    request<{ translations: Record<string, string> }>('/api/translation/batch', {
      method: 'POST', body: JSON.stringify({ entries, target_lang, quality_mode: quality_mode || 'natural' })
    }),
};

// Dashboard
export const dashboardAPI = {
  stats: () => reportsAPI.dashboardStats(),
  health: () => request<{ status: string }>('/api/health'),
};

// Audit
export const auditAPI = {
  logs: (limit?: number, entity_type?: string, offset?: number) => {
    const params = new URLSearchParams({ limit: String(limit ?? 50), offset: String(offset ?? 0) });
    if (entity_type) params.set('entity_type', entity_type);
    return request<{ logs: Array<{ id: number; action: string; entity_type: string; entity_id: number | null; details: string | null; created_at: string }>; total: number; limit: number; offset: number }>(`/api/audit-logs?${params}`);
  },
  entityTypes: () => request<{ entity_types: string[] }>('/api/audit-logs/entity-types'),
};

// Tasks
export const tasksAPI = {
  list: () => request<Task[]>('/api/tasks/'),
  create: (data: { title: string; description?: string; due_at: string; priority?: string }) =>
    request<Task>('/api/tasks/', { method: 'POST', body: JSON.stringify(data) }),
  update: (id: number, data: Partial<{ title: string; description: string; due_at: string; priority: string }>) =>
    request<Task>(`/api/tasks/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  complete: (id: number) => request<Task>(`/api/tasks/${id}/complete`, { method: 'POST' }),
  delete: (id: number) => request(`/api/tasks/${id}`, { method: 'DELETE' }),
  downloadIcal: async (id: number) => {
    const res = await fetch(`${API_BASE}/api/tasks/${id}/ical`, {
      headers: API_KEY ? { 'x-api-key': API_KEY } : undefined,
    });
    if (!res.ok) throw new Error('Failed to download iCal');
    return res.blob();
  },
};

// Email
export const emailAPI = {
  checkCredentials: () => request<{ configured: boolean }>('/api/email/credentials'),
  saveCredentials: (email: string, app_password: string, imap_host?: string) =>
    request<{ status: string }>('/api/email/credentials', { method: 'POST', body: JSON.stringify({ email, app_password, imap_host }) }),
  removeCredentials: () => request('/api/email/credentials', { method: 'DELETE' }),
  getInbox: (days: number = 7, limit: number = 20) =>
    request<{ emails: EmailItem[] }>(`/api/email/inbox?days=${days}&limit=${limit}`),
  getSummary: (days: number = 3, target_language: string = 'en') =>
    request<EmailSummary>(`/api/email/summarize?days=${days}&target_language=${encodeURIComponent(target_language)}`),
  getMessage: (uid: string) =>
    request<import('./types').EmailFull>(`/api/email/message/${encodeURIComponent(uid)}`),
  sendEmail: (to: string, subject: string, body: string, reply_to_message_id?: string) =>
    request<{ status: string; to: string }>('/api/email/send', {
      method: 'POST', body: JSON.stringify({ to, subject, body, reply_to_message_id }),
    }),
  aiCompose: (instruction: string, target_language: string = 'en', context?: string, action: string = 'compose') =>
    request<import('./types').EmailComposeResult>('/api/email/compose', {
      method: 'POST', body: JSON.stringify({ instruction, target_language, context, action }),
    }),
};

// Push Notifications
export const pushAPI = {
  getVapidKey: () => request<{ public_key: string }>('/api/push/vapid-public-key'),
  subscribe: (user_ref: string, subscription: PushSubscriptionJSON) =>
    request('/api/push/subscribe', { method: 'POST', body: JSON.stringify({ user_ref, subscription }) }),
  unsubscribe: (endpoint: string) =>
    request('/api/push/subscribe', { method: 'DELETE', body: JSON.stringify({ endpoint }) }),
};

// Alerts
export const alertsAPI = {
  pending: () => request<{ alerts: PendingAlert[] }>('/api/alerts/pending'),
};

// Google Calendar
export const calendarAPI = {
  checkCredentials: () => request<{ configured: boolean }>('/api/calendar/credentials'),
  saveCredentials: (email: string, app_password: string) =>
    request<{ status: string }>('/api/calendar/credentials', {
      method: 'POST', body: JSON.stringify({ email, app_password }),
    }),
  removeCredentials: () => request('/api/calendar/credentials', { method: 'DELETE' }),
  getEvents: (days_ahead: number = 30) =>
    request<{ events: Array<{ uid: string; summary: string; description: string; dtstart: string; dtend: string }> }>(
      `/api/calendar/events?days_ahead=${days_ahead}`
    ),
  pushEvent: (title: string, description: string, due_date: string) =>
    request<{ status: string; event_uid: string }>('/api/calendar/events', {
      method: 'POST', body: JSON.stringify({ title, description, due_date }),
    }),
  deleteEvent: (event_uid: string) =>
    request('/api/calendar/events/' + encodeURIComponent(event_uid), { method: 'DELETE' }),
};

// Field Survey
export const fieldSurveyAPI = {
  list: (limit = 100, offset = 0) =>
    request<import('./types').FieldSurveyResponse[]>(`/api/field-survey/?limit=${limit}&offset=${offset}`),
  create: (data: Record<string, unknown>) =>
    request<import('./types').FieldSurveyResponse>('/api/field-survey/', {
      method: 'POST', body: JSON.stringify(data),
    }),
  get: (responseId: string) =>
    request<import('./types').FieldSurveyResponse>(`/api/field-survey/${encodeURIComponent(responseId)}`),
  delete: (responseId: string) =>
    request(`/api/field-survey/${encodeURIComponent(responseId)}`, { method: 'DELETE' }),
};

// Patients (unified)
export const patientsAPI = {
  list: (type?: string, limit = 100, offset = 0) => {
    const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    if (type) params.set('type', type);
    return request<Patient[]>(`/api/patients/?${params}`);
  },
  create: (data: PatientFormData) =>
    request<Patient>('/api/patients/', { method: 'POST', body: JSON.stringify(data) }),
  get: (id: number) => request<Patient>(`/api/patients/${id}`),
  update: (id: number, data: PatientFormData) =>
    request<Patient>(`/api/patients/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: number) => request(`/api/patients/${id}`, { method: 'DELETE' }),
  assessGrowth: (data: { age_months: number; weight: number; height: number; gender: string }) =>
    request<GrowthResult>('/api/patients/assess-growth', { method: 'POST', body: JSON.stringify(data) }),
  visualScreening: (id: number, file: File, worker_note = '', ui_locale = 'en') =>
    uploadFile<{ result: ScreeningResult }>(`/api/patients/${id}/visual-screening`, file, { worker_note, ui_locale }),
  stats: () => request<PatientStats>('/api/patients/stats/summary'),
  alerts: () => request<{ alerts: PatientAlert[]; count: number }>('/api/patients/alerts/all'),
  listMedia: (patientId: number) =>
    request<Document[]>(`/api/patients/${patientId}/media`),
  uploadMedia: (patientId: number, file: File, options: { media_kind?: string; source_type?: string; visit_id?: number; worker_note?: string } = {}) => {
    const fields: Record<string, string> = {};
    if (options.media_kind) fields.media_kind = options.media_kind;
    if (options.source_type) fields.source_type = options.source_type;
    if (options.visit_id !== undefined) fields.visit_id = String(options.visit_id);
    if (options.worker_note) fields.worker_note = options.worker_note;
    return uploadFile<Document>(`/api/patients/${patientId}/media`, file, fields);
  },
  reviewMedia: (mediaId: number, doctor_name: string, doctor_registration: string, doctor_notes?: string) =>
    request<Document>(`/api/patients/media/${mediaId}/review`, {
      method: 'PUT',
      body: JSON.stringify({ doctor_name, doctor_registration, doctor_notes }),
    }),
  // Prescriptions
  createPrescription: (patientId: number, draft_json: string, screening_json?: string) =>
    request<Prescription>(`/api/patients/${patientId}/prescriptions`, {
      method: 'POST', body: JSON.stringify({ patient_id: patientId, draft_json, screening_json }),
    }),
  listPrescriptions: (patientId: number) =>
    request<Prescription[]>(`/api/patients/${patientId}/prescriptions`),
  getPrescription: (rxId: number) =>
    request<Prescription>(`/api/patients/prescriptions/${rxId}`),
  verifyPrescription: (rxId: number, doctor_name: string, doctor_registration: string) =>
    request<Prescription>(`/api/patients/prescriptions/${rxId}/verify`, {
      method: 'PUT', body: JSON.stringify({ doctor_name, doctor_registration }),
    }),
};

// Patient Encounters (field visits linked to a patient)
export const encountersAPI = {
  list: (patientId: number, limit = 50, offset = 0) =>
    request<PatientEncounter[]>(`/api/patients/${patientId}/encounters?limit=${limit}&offset=${offset}`),
  create: (patientId: number, data: EncounterFormData) =>
    request<PatientEncounter>(`/api/patients/${patientId}/encounters`, {
      method: 'POST', body: JSON.stringify(data),
    }),
  get: (patientId: number, encounterId: number) =>
    request<PatientEncounter>(`/api/patients/${patientId}/encounters/${encounterId}`),
  update: (patientId: number, encounterId: number, data: EncounterFormData) =>
    request<PatientEncounter>(`/api/patients/${patientId}/encounters/${encounterId}`, {
      method: 'PUT', body: JSON.stringify(data),
    }),
  delete: (patientId: number, encounterId: number) =>
    request(`/api/patients/${patientId}/encounters/${encounterId}`, { method: 'DELETE' }),
  createWithPatient: (data: PatientWithEncounterFormData) =>
    request<{ patient: Patient; encounters: PatientEncounter[] }>('/api/patients/create-with-encounter', {
      method: 'POST', body: JSON.stringify(data),
    }),
};

// Analytics
export const analyticsAPI = {
  dashboard: () =>
    request<AnalyticsDashboard>('/api/analytics/dashboard'),
  patientTrends: (days = 30) =>
    request<{ trend: PatientTrendPoint[]; days: number }>(`/api/analytics/patient-trends?days=${days}`),
  vitals: () =>
    request<AnalyticsVitals>('/api/analytics/vitals'),
  workerPerformance: () =>
    request<{ workers: WorkerPerformance[] }>('/api/analytics/worker-performance'),
};

// Government Schemes
export const schemesAPI = {
  list: () =>
    request<{ schemes: Array<{ id: string; name: string; category: string; target: string; benefit: string; eligibility: string; website?: string }>; total: number }>('/api/schemes/list'),
  query: (query: string, language = 'en', scheme_id?: string) =>
    request<{ query: string; answer: string; relevant_schemes: string[]; language: string }>('/api/schemes/info', {
      method: 'POST',
      body: JSON.stringify({ query, language, scheme_id }),
    }),
  getScheme: (scheme_id: string) =>
    request<{ id: string; name: string; category: string; target: string; benefit: string; eligibility: string; website?: string }>(`/api/schemes/info/${encodeURIComponent(scheme_id)}`),
};

// Health News & Seva Feed
export const newsAPI = {
  feed: (opts: { lang?: string; state?: string; category?: string; tab?: 'news' | 'seva' } = {}) => {
    const params = new URLSearchParams();
    if (opts.lang) params.set('lang', opts.lang);
    if (opts.state) params.set('state', opts.state);
    if (opts.category) params.set('category', opts.category);
    if (opts.tab) params.set('tab', opts.tab);
    const qs = params.toString();
    return request<{ items: Array<{ id: string; title: string; summary: string; category: string; source: string; date: string; url: string; tab: string }>; total: number; tab: string; lang: string }>(`/api/news/feed${qs ? `?${qs}` : ''}`);
  },
  categories: (tab?: 'news' | 'seva') =>
    request<{ categories: Array<{ id: string; label: string }>; tab: string }>(`/api/news/categories${tab ? `?tab=${tab}` : ''}`),
  clearCache: () => request('/api/news/cache', { method: 'DELETE' }),
};
