'use client';

import { useState } from 'react';
import { useTranslation } from '@/lib/i18n';
import { copyText, shareWhatsApp, canNativeShare, nativeShare } from '@/lib/shareUtils';

interface ShareSheetProps {
  isOpen: boolean;
  onClose: () => void;
  text: string;
  title?: string;
}

export default function ShareSheet({ isOpen, onClose, text, title }: ShareSheetProps) {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);

  if (!isOpen) return null;

  const handleCopy = async () => {
    const ok = await copyText(text);
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleWhatsApp = () => {
    shareWhatsApp(text);
    onClose();
  };

  const handleNative = async () => {
    await nativeShare({ title: title || 'Sahaayak Seva', text });
    onClose();
  };

  return (
    <>
      <div className="fixed inset-0 bg-black/40 z-50" onClick={onClose} />
      <div className="fixed bottom-0 left-0 right-0 bg-white rounded-t-2xl z-50 p-4 pb-8 shadow-xl max-w-lg mx-auto">
        <div className="flex justify-between items-center mb-4">
          <h3 className="font-semibold text-gray-900">{t('share.title')}</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl">&times;</button>
        </div>
        <div className="grid grid-cols-3 gap-3">
          <button
            onClick={handleWhatsApp}
            className="flex flex-col items-center gap-2 p-3 rounded-xl hover:bg-green-50 transition-colors"
          >
            <span className="text-2xl">💬</span>
            <span className="text-xs text-gray-600">{t('share.whatsapp')}</span>
          </button>
          <button
            onClick={handleCopy}
            className="flex flex-col items-center gap-2 p-3 rounded-xl hover:bg-blue-50 transition-colors"
          >
            <span className="text-2xl">{copied ? '✅' : '📋'}</span>
            <span className="text-xs text-gray-600">{copied ? t('share.copied') : t('share.copy')}</span>
          </button>
          {canNativeShare() && (
            <button
              onClick={handleNative}
              className="flex flex-col items-center gap-2 p-3 rounded-xl hover:bg-purple-50 transition-colors"
            >
              <span className="text-2xl">📤</span>
              <span className="text-xs text-gray-600">{t('share.native_share')}</span>
            </button>
          )}
        </div>
      </div>
    </>
  );
}

