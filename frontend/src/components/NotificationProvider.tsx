'use client';

import { useEffect, useRef } from 'react';
import { alertsAPI } from '@/lib/api';

const POLL_INTERVAL = 30000; // 30 seconds

export default function NotificationProvider() {
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    async function checkAlerts() {
      try {
        const data = await alertsAPI.pending();
        if (data?.alerts?.length && 'Notification' in window && Notification.permission === 'granted') {
          for (const alert of data.alerts) {
            new Notification(alert.title, {
              body: alert.description || `${alert.type} due: ${alert.due}`,
              icon: '/icons/logo-namaste.png',
              tag: `${alert.type}-${alert.id}`,
            });
          }
        }
      } catch {
        // Backend may be sleeping, ignore
      }
    }

    // Request notification permission
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission().catch(() => {});
    }

    // Start polling
    checkAlerts();
    intervalRef.current = setInterval(checkAlerts, POLL_INTERVAL);

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, []);

  return null; // This component renders nothing
}

