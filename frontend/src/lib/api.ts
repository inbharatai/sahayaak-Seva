import type {
  Child, ChildFormData, Mother, MotherFormData, GrowthResult,
  Visit, Report, Note, Reminder, DashboardStats, ChildStats,
  Alert, Document, Memory, NewsCardData, FeedMeta, ScreeningResult, QuickGuide,
  Task, EmailItem, EmailSummary, PendingAlert,
} from './types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';
const API_KEY = process.env.NEXT_PUBLIC_API_KEY || '';

export function getApiBaseUrl() {
  return API_BASE;
}

const MAX_RETRIES = 2;
const RETRY_DELAY_MS = 800;

async function request<T = unknown>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const baseHeaders: Record<string, string> = {
    ...(API_KEY ? { 'x-api-key': API_KEY } : {}),
  };

  let lastError: Error | null = null;
  for (let attempt = 0; attempt <= MAX_RETRIES; attempt++) {
    try {
      const res = await fetch(url, {
        headers: {
          'Content-Type': 'application/json',
          ...baseHeaders,
          ...(options.headers as Record<string, string>),
        },
        ...options,
      });
      if (!res.ok) {
        const error = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(error.detail || 'API request failed');
      }
      return res.json() as Promise<T>;
    } catch (e: unknown) {
      lastError = e instanceof Error ? e : new Error(String(e));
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
  const url = `${API_BASE}${endpoint}`;
  const formData = new FormData();
  formData.append('file', file);
  Object.entries(extraFields).forEach(([k, v]) => formData.append(k, v));
  const res = await fetch(url, {
    method: 'POST',
    body: formData,
    headers: API_KEY ? { 'x-api-key': API_KEY } : undefined,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || 'Upload failed');
  }
  return res.json() as Promise<T>;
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

// Children
export const childrenAPI = {
  list: () => request<Child[]>('/api/children/'),
  create: (data: ChildFormData) => request<Child>('/api/children/', { method: 'POST', body: JSON.stringify(data) }),
  get: (id: number) => request<Child>(`/api/children/${id}`),
  update: (id: number, data: ChildFormData) =>
    request<Child>(`/api/children/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: number) => request(`/api/children/${id}`, { method: 'DELETE' }),
  assessGrowth: (data: { age_months: number; weight: number; height: number; gender: string }) =>
    request<GrowthResult>('/api/children/assess-growth', { method: 'POST', body: JSON.stringify(data) }),
  visualScreening: (id: number, file: File, worker_note: string = '', ui_locale: string = 'en') =>
    uploadFile<{ result: ScreeningResult }>(`/api/children/${id}/visual-screening`, file, { worker_note, ui_locale }),
  stats: () => request<ChildStats>('/api/children/stats/summary'),
};

// Mothers
export const mothersAPI = {
  list: () => request<Mother[]>('/api/mothers/'),
  create: (data: MotherFormData) => request<Mother>('/api/mothers/', { method: 'POST', body: JSON.stringify(data) }),
  get: (id: number) => request<Mother>(`/api/mothers/${id}`),
  update: (id: number, data: MotherFormData) =>
    request<Mother>(`/api/mothers/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: number) => request(`/api/mothers/${id}`, { method: 'DELETE' }),
  visualScreening: (id: number, file: File, worker_note: string = '', ui_locale: string = 'en') =>
    uploadFile<{ result: ScreeningResult }>(`/api/mothers/${id}/visual-screening`, file, { worker_note, ui_locale }),
  alerts: () => request<{ alerts: Alert[]; count: number }>('/api/mothers/alerts/all'),
  stats: () => request('/api/mothers/stats/summary'),
};

// Nutrition
export const nutritionAPI = {
  getAdvice: (category: string, vegetarian: boolean = false, language: string = 'en') =>
    request<{ advice: string }>('/api/nutrition/advice', { method: 'POST', body: JSON.stringify({ category, vegetarian, language }) }),
  categories: () => request('/api/nutrition/categories'),
  quickGuide: (category: string) => request<QuickGuide>(`/api/nutrition/quick-guide/${encodeURIComponent(category)}`),
};

// Schemes
export const schemesAPI = {
  list: () => request('/api/schemes/list'),
  getInfo: (scheme_name?: string, query?: string, state?: string) =>
    request<{ information: string }>('/api/schemes/info', { method: 'POST', body: JSON.stringify({ scheme_name, query, state }) }),
  getById: (id: string) => request<{ information: string }>(`/api/schemes/info/${encodeURIComponent(id)}`),
};

// OCR / Scanner
export const scannerAPI = {
  scan: (file: File, category?: string) => uploadFile<Document>('/api/ocr/scan', file, { category: category || 'general' }),
  listDocuments: () => request<Document[]>('/api/ocr/documents'),
  getDocument: (id: number) => request<Document>(`/api/ocr/documents/${id}`),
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
  transcribe: (file: File) => uploadFile<{ text: string }>('/api/voice/transcribe', file),
  speak: (text: string, lang: string = 'en') => request(`/api/voice/speak?text=${encodeURIComponent(text)}&lang=${lang}`, { method: 'POST' }),
  ask: (file: File) => uploadFile<{ question?: string; answer: string }>('/api/voice/ask', file),
  conversation: (file: File, opts: { child_id?: number; mother_id?: number; worker_name?: string; target_language?: string } = {}) => {
    const fields: Record<string, string> = {};
    if (opts.child_id) fields.child_id = String(opts.child_id);
    if (opts.mother_id) fields.mother_id = String(opts.mother_id);
    if (opts.worker_name) fields.worker_name = opts.worker_name;
    if (opts.target_language) fields.target_language = opts.target_language;
    return uploadFile<import('./types').ConversationResult>('/api/voice/conversation', file, fields);
  },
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
  logs: (limit?: number) => request(`/api/audit-logs?limit=${limit || 50}`),
};

// News & Updates
export const newsAPI = {
  getFeed: (lang: string, state: string, category: string, tab: string, limit?: number) => {
    const params = new URLSearchParams({ lang, state, category, tab });
    if (limit) params.set('limit', String(limit));
    return request<{ cards: NewsCardData[]; meta: FeedMeta }>(`/api/news/feed?${params.toString()}`);
  },
  getCategories: (tab: string) => request(`/api/news/categories?tab=${encodeURIComponent(tab)}`),
  clearCache: () => request('/api/news/cache', { method: 'DELETE' }),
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
