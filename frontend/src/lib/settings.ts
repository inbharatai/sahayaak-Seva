export type LanguageQualityMode = 'literal' | 'natural' | 'formal';

const QUALITY_MODE_KEY = 'sahaayak_seva_quality_mode';
const SCHEME_STATE_KEY = 'sahaayak_seva_scheme_state';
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
  migrateKey('sahayak_seva_scheme_state',  SCHEME_STATE_KEY);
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

export function getPreferredSchemeState(): string {
  if (typeof window === 'undefined') return '';
  return localStorage.getItem(SCHEME_STATE_KEY) || '';
}

export function setPreferredSchemeState(state: string): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem(SCHEME_STATE_KEY, state.trim());
}

export function getPreferredWhatsAppNumber(): string {
  if (typeof window === 'undefined') return '';
  return localStorage.getItem(WHATSAPP_NUMBER_KEY) || '';
}

export function setPreferredWhatsAppNumber(number: string): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem(WHATSAPP_NUMBER_KEY, number.trim());
}
