const NOTIFICATION_STORAGE_KEY = 'sahaayak_seva_notified_reminders';

export function isNotificationSupported() {
  return typeof window !== 'undefined' && 'Notification' in window;
}

export async function requestNotificationPermission() {
  if (!isNotificationSupported()) return 'denied';
  return Notification.requestPermission();
}

export function getNotificationPermission() {
  if (!isNotificationSupported()) return 'denied';
  return Notification.permission;
}

export function getSeenReminderKeys(): string[] {
  if (typeof window === 'undefined') return [];
  try {
    const raw = localStorage.getItem(NOTIFICATION_STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

export function rememberReminderKey(key: string) {
  if (typeof window === 'undefined') return;
  const current = new Set(getSeenReminderKeys());
  current.add(key);
  localStorage.setItem(NOTIFICATION_STORAGE_KEY, JSON.stringify(Array.from(current)));
}

export async function showReminderNotification(title: string, body: string, tag: string) {
  if (!isNotificationSupported() || Notification.permission !== 'granted') return;

  if (navigator.serviceWorker) {
    const registration = await navigator.serviceWorker.getRegistration();
    if (registration) {
      await registration.showNotification(title, {
        body,
        tag,
        icon: '/icons/logo-namaste.png',
        badge: '/icons/logo-namaste.png',
        data: { url: '/reports' },
      });
      return;
    }
  }

  new Notification(title, { body, tag });
}

