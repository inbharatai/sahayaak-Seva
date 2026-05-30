'use client';

import { useEffect } from 'react';
import { getApiBaseUrl } from '@/lib/api';

export default function ServiceWorkerRegistrar() {
  useEffect(() => {
    if (!('serviceWorker' in navigator)) return;

    if (process.env.NODE_ENV !== 'production') {
      const cleanupDevServiceWorkers = async () => {
        try {
          const registrations = await navigator.serviceWorker.getRegistrations();
          await Promise.all(registrations.map((registration) => registration.unregister()));
          if ('caches' in window) {
            const cacheKeys = await caches.keys();
            await Promise.all(cacheKeys.map((cacheKey) => caches.delete(cacheKey)));
          }
          if (navigator.serviceWorker.controller && !sessionStorage.getItem('sw-dev-reset')) {
            sessionStorage.setItem('sw-dev-reset', '1');
            window.location.reload();
            return;
          }
          sessionStorage.removeItem('sw-dev-reset');
        } catch {
          // Ignore dev cleanup failures
        }
      };

      void cleanupDevServiceWorkers();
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
