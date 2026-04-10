'use client';

import Link from 'next/link';
import { useTranslation } from '@/lib/i18n';

export default function NotFound() {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] px-4">
      <div className="text-6xl mb-4">🔍</div>
      <h2 className="text-xl font-semibold text-gray-900 mb-2">{t('common.page_not_found')}</h2>
      <p className="text-gray-500 text-sm mb-6">{t('common.page_not_found_desc')}</p>
      <Link
        href="/dashboard"
        className="px-6 py-2.5 bg-seva-500 text-white rounded-lg font-medium hover:bg-seva-600 transition-colors"
      >
        {t('common.go_to_dashboard')}
      </Link>
    </div>
  );
}
