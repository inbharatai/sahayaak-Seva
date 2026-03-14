'use client';

import { useEffect, useState } from 'react';
import { isOnline, getOfflineQueue, syncOfflineData } from '@/lib/offline';
import { useTranslation } from '@/lib/i18n';
import { useAuth } from './AuthProvider';
import LanguageSelector from './LanguageSelector';
import { getApiBaseUrl } from '@/lib/api';

export default function Header({ onMenuToggle }: { onMenuToggle: () => void }) {
  const [online, setOnline] = useState(true);
  const [queueCount, setQueueCount] = useState(0);
  const [syncing, setSyncing] = useState(false);
  const { t } = useTranslation();
  const { user, signOut } = useAuth();

  useEffect(() => {
    setOnline(isOnline());
    setQueueCount(getOfflineQueue().length);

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
    try {
      await syncOfflineData(getApiBaseUrl());
      setQueueCount(getOfflineQueue().length);
    } catch (e) {
      console.error('Sync failed:', e);
    } finally {
      setSyncing(false);
    }
  };

  return (
    <header className="bg-white shadow-sm border-b px-4 py-3 flex items-center justify-between sticky top-0 z-30">
      <div className="flex items-center gap-3">
        <button
          onClick={onMenuToggle}
          className="md:hidden p-2 rounded-lg hover:bg-gray-100"
          aria-label="Toggle menu"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <h2 className="text-lg font-semibold text-gray-800 hidden sm:block">{t('app.name')}</h2>
      </div>

      <div className="flex items-center gap-3">
        {user?.email && (
          <div className="hidden lg:flex flex-col text-right">
            <span className="text-xs font-medium text-gray-700">{user.email}</span>
            <button onClick={() => signOut()} className="text-[11px] text-seva-700 hover:underline">
              {t('common.sign_out')}
            </button>
          </div>
        )}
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
        <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium ${
          online ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
        }`}>
          <span className={`w-2 h-2 rounded-full ${online ? 'bg-green-500' : 'bg-red-500'} animate-pulse-dot`} />
          {online ? t('common.online') : t('common.offline')}
        </div>
      </div>
    </header>
  );
}
