'use client';

import { useTranslation } from '@/lib/i18n';

export default function LanguageSelector() {
  const { locale, setLocale, languages, t } = useTranslation();

  return (
    <select
      value={locale}
      onChange={(e) => setLocale(e.target.value)}
      className="border rounded-lg px-2 py-1.5 text-xs bg-white text-gray-700 focus:outline-none focus:ring-2 focus:ring-seva-500"
      aria-label={t('language.select')}
    >
      {languages.map((lang) => (
        <option key={lang.code} value={lang.code}>
          {lang.nativeName}
        </option>
      ))}
    </select>
  );
}
