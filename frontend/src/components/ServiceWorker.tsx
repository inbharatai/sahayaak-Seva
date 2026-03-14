'use client';

import { useEffect } from 'react';
import { getApiBaseUrl } from '@/lib/api';

export default function ServiceWorkerRegistrar() {
  useEffect(() => {
    if ('serviceWorker' in navigator) {
      const serviceWorkerUrl = `/sw.js?apiBase=${encodeURIComponent(getApiBaseUrl())}`;
      navigator.serviceWorker.register(serviceWorkerUrl).then((registration) => {
        if (registration.active) {
          registration.active.postMessage({ type: 'SYNC_REMINDERS' });
        }
      }).catch(() => {
        // Service worker registration failed
      });
    }
  }, []);
  return null;
}
