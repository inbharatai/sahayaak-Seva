'use client';

import { useState } from 'react';
import { useTranslation } from '@/lib/i18n';

export default function MedicalDisclaimer() {
  const [dismissed, setDismissed] = useState(false);
  const { t } = useTranslation();

  if (dismissed) return null;

  return (
    <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 mb-4" role="alert">
      <div className="flex items-start gap-2">
        <span className="text-amber-600 text-lg flex-shrink-0" aria-hidden="true">⚕️</span>
        <div className="flex-1">
          <p className="text-amber-800 text-xs font-medium">
            {t('disclaimer.medical_title')}
          </p>
          <p className="text-amber-700 text-xs mt-0.5">
            {t('disclaimer.medical_body')}
          </p>
        </div>
        <button
          onClick={() => setDismissed(true)}
          className="text-amber-400 hover:text-amber-600 text-sm flex-shrink-0"
          aria-label="Dismiss disclaimer"
        >
          ✕
        </button>
      </div>
    </div>
  );
}
