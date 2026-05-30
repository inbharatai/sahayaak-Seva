'use client';

import { useEffect } from 'react';
import { notesAPI } from '@/lib/api';
import { getNotificationPermission, getSeenReminderKeys, rememberReminderKey, showReminderNotification } from '@/lib/notifications';

interface Reminder {
  id: number;
  title: string;
  description: string | null;
  due_date: string;
  is_completed: number;
  notified: number;
  category: string | null;
}

function shouldNotify(reminder: Reminder) {
  if (reminder.is_completed || reminder.notified) return false;
  const dueAt = new Date(reminder.due_date).getTime();
  const now = Date.now();
  const threshold = 15 * 60 * 1000;
  return dueAt <= now + threshold;
}

export default function ReminderNotifier() {
  useEffect(() => {
    if (getNotificationPermission() !== 'granted') {
      return;
    }

    let cancelled = false;

    async function checkReminders() {
      try {
        if (navigator.serviceWorker?.controller) {
          navigator.serviceWorker.controller.postMessage({ type: 'SYNC_REMINDERS' });
        }

        const reminders: Reminder[] = await notesAPI.pendingReminders();
        if (cancelled) return;

        const seen = new Set(getSeenReminderKeys());
        for (const reminder of reminders) {
          const notificationKey = `${reminder.id}:${reminder.due_date}`;
          if (!shouldNotify(reminder) || seen.has(notificationKey)) {
            continue;
          }

          const body = reminder.description || `Due ${new Date(reminder.due_date).toLocaleString()}`;
          await showReminderNotification(reminder.title, body, notificationKey);
          rememberReminderKey(notificationKey);
        }
      } catch {
        // ignore transient polling errors
      }
    }

    checkReminders();
    const interval = window.setInterval(checkReminders, 60 * 1000);
    const onVisibilityChange = () => {
      if (document.visibilityState !== 'visible') {
        checkReminders();
      }
    };
    document.addEventListener('visibilitychange', onVisibilityChange);

    return () => {
      cancelled = true;
      window.clearInterval(interval);
      document.removeEventListener('visibilitychange', onVisibilityChange);
    };
  }, []);

  return null;
}
