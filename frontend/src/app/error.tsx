'use client';

import { useTranslation } from '@/lib/i18n';

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] px-4">
      <div className="text-6xl mb-4">⚠️</div>
      <h2 className="text-xl font-semibold text-gray-900 mb-2">{t('common.something_went_wrong')}</h2>
      <p className="text-gray-500 text-sm mb-6 text-center max-w-md">
        {t('common.error_description')}
      </p>
      <button
        onClick={reset}
        className="px-6 py-2.5 bg-seva-500 text-white rounded-lg font-medium hover:bg-seva-600 transition-colors"
      >
        {t('common.try_again')}
      </button>
    </div>
  );
}
