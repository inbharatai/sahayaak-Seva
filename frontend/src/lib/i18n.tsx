'use client';

import { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import en, { type Translations } from '@/locales/en';
import hi from '@/locales/hi';
import ta from '@/locales/ta';
import te from '@/locales/te';
import kn from '@/locales/kn';
import ml from '@/locales/ml';
import mr from '@/locales/mr';
import gu from '@/locales/gu';
import bn from '@/locales/bn';
import pa from '@/locales/pa';
import od from '@/locales/od';
import asm from '@/locales/asm';
import ur from '@/locales/ur';

const locales: Record<string, any> = {
  en, hi, ta, te, kn, ml, mr, gu, bn, pa, or: od, as: asm, ur,
};

export const LANGUAGES = [
  { code: 'en', name: 'English', nativeName: 'English' },
  { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी' },
  { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்' },
  { code: 'te', name: 'Telugu', nativeName: 'తెలుగు' },
  { code: 'kn', name: 'Kannada', nativeName: 'ಕನ್ನಡ' },
  { code: 'ml', name: 'Malayalam', nativeName: 'മലയാളം' },
  { code: 'mr', name: 'Marathi', nativeName: 'मराठी' },
  { code: 'gu', name: 'Gujarati', nativeName: 'ગુજરાતી' },
  { code: 'bn', name: 'Bengali', nativeName: 'বাংলা' },
  { code: 'pa', name: 'Punjabi', nativeName: 'ਪੰਜਾਬੀ' },
  { code: 'or', name: 'Odia', nativeName: 'ଓଡ଼ିଆ' },
  { code: 'as', name: 'Assamese', nativeName: 'অসমীয়া' },
  { code: 'ur', name: 'Urdu', nativeName: 'اردو' },
];

interface I18nContextType {
  locale: string;
  setLocale: (locale: string) => void;
  t: (key: string) => string;
  languages: typeof LANGUAGES;
}

const I18nContext = createContext<I18nContextType>({
  locale: 'en',
  setLocale: () => {},
  t: (key: string) => key,
  languages: LANGUAGES,
});

function resolve(obj: Record<string, unknown>, path: string): string {
  const keys = path.split('.');
  let cur: unknown = obj;
  for (const k of keys) {
    if (cur == null || typeof cur !== 'object') return '';
    cur = (cur as Record<string, unknown>)[k];
  }
  return typeof cur === 'string' ? cur : '';
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState('en');

  useEffect(() => {
    // Migrate old spelling key → new spelling key (one-time, silent)
    const OLD_KEY = 'sahayak_seva_locale';
    const NEW_KEY = 'sahaayak_seva_locale';
    const oldVal = localStorage.getItem(OLD_KEY);
    if (oldVal && !localStorage.getItem(NEW_KEY)) {
      localStorage.setItem(NEW_KEY, oldVal);
      localStorage.removeItem(OLD_KEY);
    }
    const saved = localStorage.getItem(NEW_KEY);
    if (saved && locales[saved]) setLocaleState(saved);
  }, []);

  const setLocale = useCallback((code: string) => {
    if (locales[code]) {
      setLocaleState(code);
      localStorage.setItem('sahaayak_seva_locale', code);
    }
  }, []);

  const t = useCallback((key: string): string => {
    const val = resolve(locales[locale], key);
    if (val) return val;
    return resolve(locales.en, key) || key;
  }, [locale]);

  return (
    <I18nContext.Provider value={{ locale, setLocale, t, languages: LANGUAGES }}>
      {children}
    </I18nContext.Provider>
  );
}

export function useTranslation() {
  return useContext(I18nContext);
}
