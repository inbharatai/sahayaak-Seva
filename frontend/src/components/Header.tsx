'use client';

import Image from 'next/image';
import { useEffect, useState } from 'react';
import { isOnline, getOfflineQueue, syncOfflineData } from '@/lib/offline';
import { getQueuedAudioCount, processAudioQueue } from '@/lib/audioQueue';
import { voiceAPI } from '@/lib/api';
import { buildUploadedAudioDiagnostics } from '@/lib/audioDiagnostics';
import type { ExtractionMode } from '@/lib/types';
import { useTranslation } from '@/lib/i18n';
import { useAuth } from './AuthProvider';
import LanguageSelector from './LanguageSelector';
import ThemeToggle from './ThemeToggle';
import { getApiBaseUrl } from '@/lib/api';

export default function Header({ onMenuToggle }: { onMenuToggle: () => void }) {
  const [online, setOnline] = useState(true);
  const [queueCount, setQueueCount] = useState(0);
  const [audioQueueCount, setAudioQueueCount] = useState(0);
  const [syncing, setSyncing] = useState(false);
  const [syncError, setSyncError] = useState<string | null>(null);
  const { t } = useTranslation();
  const { user, signOut } = useAuth();

  useEffect(() => {
    setOnline(isOnline());
    const pending = getOfflineQueue().length;
    setQueueCount(pending);
    getQueuedAudioCount().then(setAudioQueueCount).catch(() => {});

    if (isOnline() && pending > 0) {
      handleSync();
    }

    const handleOnline = () => {
      setOnline(true);
      handleSync();
    };
    const handleOffline = () => setOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const handleSync = async () => {
    setSyncing(true);
    setSyncError(null);
    try {
      const result = await syncOfflineData(getApiBaseUrl());
      setQueueCount(getOfflineQueue().length);
      if (result.failed > 0) {
        setSyncError(`${result.failed} item${result.failed > 1 ? 's' : ''} failed to sync`);
      }
      // Process queued audio recordings with proper transcribe + extract callbacks
      const transcribeFn = async (file: File, language: string) => {
        const res = await voiceAPI.transcribeLong(file, {
          language,
          translate_to_english: true,
          audio_metadata: await buildUploadedAudioDiagnostics(file),
        });
        return res.transcript;
      };
      const extractFn = async (transcript: string, mode: string, context?: string) => {
        return voiceAPI.extract(transcript, mode as ExtractionMode, context);
      };
      const processed = await processAudioQueue(transcribeFn, extractFn);
      if (processed > 0) {
        const remaining = await getQueuedAudioCount();
        setAudioQueueCount(remaining);
      }
    } catch (e) {
      console.error('Sync failed:', e);
      setSyncError(e instanceof Error ? e.message : 'Sync failed');
    } finally {
      setSyncing(false);
    }
  };

  return (
    <>
      <header className="bg-white dark:bg-gray-900 shadow-sm border-b dark:border-gray-700 px-4 py-3 flex items-center justify-between sticky top-0 z-30">
        <div className="flex items-center gap-3">
          <button
            onClick={onMenuToggle}
            className="md:hidden p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700"
            aria-label="Toggle menu"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>
          <div className="flex items-center gap-3 rounded-2xl border border-amber-100 dark:border-gray-600 bg-gradient-to-r from-white via-amber-50 to-white dark:from-gray-800 dark:via-gray-800 dark:to-gray-800 px-2.5 py-1.5 shadow-sm">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white dark:bg-gray-700 ring-1 ring-amber-200 dark:ring-gray-600 shadow-[0_6px_18px_rgba(245,158,11,0.24)] dark:shadow-none">
              <Image src="/icons/logo-namaste.png" alt={t('app.name')} width={40} height={40} className="h-10 w-10 rounded-xl object-contain" />
            </div>
            <div className="min-w-0">
              <h2 className="text-base font-bold leading-tight text-gray-900 dark:text-gray-100 sm:text-lg">{t('app.name')}</h2>
              <p className="hidden text-[11px] font-semibold uppercase tracking-[0.18em] text-amber-700 dark:text-amber-400 sm:block">{t('app.tagline')}</p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {user?.email && (
            <div className="hidden lg:flex flex-col text-right">
              <span className="text-xs font-medium text-gray-700 dark:text-gray-300">{user.email}</span>
              <button onClick={() => signOut()} className="text-[11px] text-seva-700 hover:underline">
                {t('common.sign_out')}
              </button>
            </div>
          )}
          <ThemeToggle />
          <LanguageSelector />
          {queueCount > 0 && (
            <button
              onClick={handleSync}
              disabled={syncing || !online}
              className="flex items-center gap-1 px-3 py-1.5 bg-primary-100 text-primary-700 rounded-full text-xs font-medium"
            >
              {syncing ? `⏳ ${t('common.syncing')}` : `📤 ${queueCount} ${t('common.pending')}`}
            </button>
          )}
          {audioQueueCount > 0 && (
            <span className="flex items-center gap-1 px-3 py-1.5 bg-amber-100 text-amber-700 rounded-full text-xs font-medium">
              🎙️ {audioQueueCount} audio
            </span>
          )}
          <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium ${
            online ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
          }`}>
            <span className={`w-2 h-2 rounded-full ${online ? 'bg-green-500' : 'bg-red-500'} animate-pulse-dot`} />
            {online ? t('common.online') : t('common.offline')}
          </div>
        </div>
      </header>
      {syncError && (
        <div className="bg-red-50 border-b border-red-200 px-4 py-2 flex items-center justify-between text-sm text-red-700">
          <span>⚠️ {syncError}</span>
          <button onClick={() => setSyncError(null)} className="ml-3 text-red-500 hover:text-red-700 font-medium">✕</button>
        </div>
      )}
    </>
  );
}


