export type SupportedTranscriptionLanguage = 'en' | 'hi' | 'bn';

export function getSupportedTranscriptionLanguage(locale?: string): SupportedTranscriptionLanguage {
  const normalized = (locale || '').trim().toLowerCase();
  const primary = normalized.split('-', 1)[0].split('_', 1)[0];

  if (primary === 'bn') return 'bn';
  if (primary === 'hi') return 'hi';
  return 'en';
}