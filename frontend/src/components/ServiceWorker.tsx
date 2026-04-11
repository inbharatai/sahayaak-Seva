'use client';

import { useEffect } from 'react';
import { getApiBaseUrl } from '@/lib/api';

export default function ServiceWorkerRegistrar() {
  useEffect(() => {
    if (!('serviceWorker' in navigator)) return;

    if (process.env.NODE_ENV !== 'production') {
      navigator.serviceWorker.getRegistrations().then((registrations) => {
        registrations.forEach((registration) => registration.unregister());
      }).catch(() => {
        // Ignore dev cleanup failures
      });
      return;
    }

    const serviceWorkerUrl = `/sw.js?apiBase=${encodeURIComponent(getApiBaseUrl())}`;
    navigator.serviceWorker.register(serviceWorkerUrl).then((registration) => {
      if (registration.active) {
        registration.active.postMessage({ type: 'SYNC_REMINDERS' });
      }
    }).catch(() => {
      // Service worker registration failed
    });
  }, []);
  return null;
}
