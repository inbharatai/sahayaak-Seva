'use client';

import { useEffect, useState } from 'react';
import { useTranslation } from '@/lib/i18n';

// Upgrade http → https when served over HTTPS to prevent Android Chrome mixed-content blocks.
function resolveApiBase(raw: string): string {
  if (typeof window !== 'undefined' &&
      window.location.protocol === 'https:' &&
      raw.startsWith('http:') &&
      !raw.includes('localhost') &&
      !raw.includes('127.0.0.1')) {
    return raw.replace(/^http:/, 'https:');
  }
  return raw;
}
const API_BASE = resolveApiBase(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8005');
const MAX_ATTEMPTS = 5;
const POLL_INTERVAL_MS = 2000;
// Bypass wakeup screen if API base is localhost (env var not configured) or non-production
const BYPASS_WAKEUP_SCREEN = process.env.NODE_ENV !== 'production' || API_BASE.includes('localhost') || API_BASE.includes('127.0.0.1');

export default function BackendWakeUp({ children }: { children: React.ReactNode }) {
  const [ready, setReady] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const { t } = useTranslation();

  useEffect(() => {
    if (BYPASS_WAKEUP_SCREEN) {
      setReady(true);
      return;
    }

    let cancelled = false;

    async function ping() {
      for (let i = 0; i < MAX_ATTEMPTS; i++) {
        if (cancelled) return;
        try {
          const res = await fetch(`${API_BASE}/api/health`, { signal: AbortSignal.timeout(5000) });
          if (res.ok) {
            if (!cancelled) setReady(true);
            return;
          }
        } catch {
          // backend still waking up
        }
        if (!cancelled) setAttempt(i + 1);
        await new Promise(r => setTimeout(r, POLL_INTERVAL_MS));
      }
      // After max attempts, let user through anyway (pages will show errors individually)
      if (!cancelled) setReady(true);
    }

    ping();
    return () => { cancelled = true; };
  }, []);

  if (ready) return <>{children}</>;

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
      <div className="max-w-sm rounded-xl border bg-white p-6 text-center shadow-sm">
        <div className="animate-spin w-10 h-10 border-4 border-seva-500 border-t-transparent rounded-full mx-auto" />
        <h2 className="mt-4 text-lg font-semibold text-gray-900">{t('common.starting_up')}</h2>
        <p className="mt-2 text-sm text-gray-500">
          {t('common.waking_server')}
        </p>
        {attempt > 2 && (
          <p className="mt-2 text-xs text-gray-400">
            {t('common.still_connecting')} ({attempt}/{MAX_ATTEMPTS})
          </p>
        )}
      </div>
    </div>
  );
}
