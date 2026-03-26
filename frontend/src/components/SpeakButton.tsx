'use client';

import { useTTS } from '@/hooks/useTTS';
import { useTranslation } from '@/lib/i18n';

interface SpeakButtonProps {
  text: string;
  lang: string;
  className?: string;
}

export default function SpeakButton({ text, lang, className = '' }: SpeakButtonProps) {
  const { speak, stop, speaking, loading } = useTTS();
  const { t } = useTranslation();

  if (!text) return null;

  return (
    <button
      onClick={() => speaking ? stop() : speak(text, lang)}
      disabled={loading}
      className={`inline-flex items-center gap-1 px-2 py-1 text-xs rounded-md transition-colors
        ${speaking ? 'bg-red-100 text-red-700 hover:bg-red-200' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}
        disabled:opacity-50 ${className}`}
      aria-label={speaking ? t('common_tts.stop_reading') : t('common_tts.read_aloud')}
      title={speaking ? t('common_tts.stop_reading') : t('common_tts.read_aloud')}
    >
      {loading ? (
        <span className="animate-spin w-3 h-3 border-2 border-gray-400 border-t-transparent rounded-full" />
      ) : speaking ? (
        <span>⏹️</span>
      ) : (
        <span>🔊</span>
      )}
    </button>
  );
}
