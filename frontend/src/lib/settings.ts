export type LanguageQualityMode = 'literal' | 'natural' | 'formal';

const QUALITY_MODE_KEY = 'sahaayak_seva_quality_mode';
const WHATSAPP_NUMBER_KEY = 'sahaayak_seva_whatsapp_number';

/** Migrate old-spelling localStorage keys → new keys (runs once, silently). */
function migrateKey(oldKey: string, newKey: string): void {
  if (typeof window === 'undefined') return;
  const old = localStorage.getItem(oldKey);
  if (old !== null && localStorage.getItem(newKey) === null) {
    localStorage.setItem(newKey, old);
    localStorage.removeItem(oldKey);
  }
}

if (typeof window !== 'undefined') {
  migrateKey('sahayak_seva_quality_mode',  QUALITY_MODE_KEY);
  migrateKey('sahayak_seva_whatsapp_number', WHATSAPP_NUMBER_KEY);
}

export function getLanguageQualityMode(): LanguageQualityMode {
  if (typeof window === 'undefined') return 'natural';
  const value = localStorage.getItem(QUALITY_MODE_KEY);
  if (value === 'literal' || value === 'natural' || value === 'formal') {
    return value;
  }
  return 'natural';
}

export function setLanguageQualityMode(mode: LanguageQualityMode): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem(QUALITY_MODE_KEY, mode);
}

export function getPreferredWhatsAppNumber(): string {
  if (typeof window === 'undefined') return '';
  return localStorage.getItem(WHATSAPP_NUMBER_KEY) || '';
}

export function setPreferredWhatsAppNumber(number: string): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem(WHATSAPP_NUMBER_KEY, number.trim());
}

// --- Worker Profile ---
export interface WorkerProfile {
  name: string;
  email: string;
  branch: string;
}

const WORKER_PROFILE_KEY = 'sahaayak_seva_worker_profile';

export function getWorkerProfile(): WorkerProfile {
  if (typeof window === 'undefined') return { name: '', email: '', branch: '' };
  try {
    const raw = localStorage.getItem(WORKER_PROFILE_KEY);
    if (raw) return JSON.parse(raw);
  } catch { /* ignore */ }
  return { name: '', email: '', branch: '' };
}

export function setWorkerProfile(profile: WorkerProfile): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem(WORKER_PROFILE_KEY, JSON.stringify(profile));
}

// --- Doctor / Clinic Profile (for prescription PDF) ---
export interface DoctorProfile {
  name: string;
  registration: string;
  clinic: string;
  address: string;
}

const DOCTOR_PROFILE_KEY = 'sahaayak_seva_doctor_profile';

export function getDoctorProfile(): DoctorProfile {
  if (typeof window === 'undefined') return { name: '', registration: '', clinic: '', address: '' };
  try {
    const raw = localStorage.getItem(DOCTOR_PROFILE_KEY);
    if (raw) return JSON.parse(raw);
  } catch { /* ignore */ }
  return { name: '', registration: '', clinic: '', address: '' };
}

export function setDoctorProfile(profile: DoctorProfile): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem(DOCTOR_PROFILE_KEY, JSON.stringify(profile));
}
