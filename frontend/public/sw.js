const CACHE_NAME = 'sahayak-seva-v3';
const SW_URL = new URL(self.location.href);
// Upgrade http → https when the SW is served over https (prevents Android Chrome mixed-content block)
function resolveApiBase(raw) {
  if (!raw) return '';
  if (self.location.protocol === 'https:' && raw.startsWith('http:')) {
    return raw.replace(/^http:/, 'https:');
  }
  return raw;
}
const API_BASE = resolveApiBase(SW_URL.searchParams.get('apiBase') || '');
const REMINDER_STORE_KEY = 'sahayak-seva-reminder-keys';

let seenReminderKeys = new Set();

function shouldNotify(reminder) {
  if (reminder.is_completed) return false;
  const dueAt = new Date(reminder.due_date).getTime();
  const now = Date.now();
  const threshold = 15 * 60 * 1000;
  return dueAt <= now + threshold;
}

async function syncPendingReminderNotifications() {
  if (!API_BASE) return; // API base unknown — skip silently
  try {
    const response = await fetch(`${API_BASE}/api/notes/reminders/pending`);
    if (!response.ok) return;

    const reminders = await response.json();
    for (const reminder of reminders) {
      const key = `${reminder.id}:${reminder.due_date}`;
      if (!shouldNotify(reminder) || seenReminderKeys.has(key)) {
        continue;
      }

      await self.registration.showNotification(reminder.title, {
        body: reminder.description || `Due ${new Date(reminder.due_date).toLocaleString()}`,
        tag: key,
        icon: '/icons/logo-namaste.png',
        badge: '/icons/logo-namaste.png',
        data: { url: '/reports' },
      });
      seenReminderKeys.add(key);
    }
  } catch {
    // ignore reminder sync errors
  }
}
const OFFLINE_URLS = [
  '/',
  '/dashboard',
  '/chat',
  '/nutrition',
  '/scanner',
  '/reports',
  '/settings',
  '/auth',
  '/patients',
  '/tasks',
  '/transcribe',
  '/field-form',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(OFFLINE_URLS).catch(() => {
        // Some URLs may fail during first install, that's ok
      });
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
      );

      if ('periodicSync' in self.registration) {
        try {
          await self.registration.periodicSync.register('reminder-sync', {
            minInterval: 15 * 60 * 1000,
          });
        } catch {
          // periodic sync may be unavailable
        }
      }
    })()
  );
  self.clients.claim();
});

self.addEventListener('message', (event) => {
  if (event.data?.type === 'SYNC_REMINDERS') {
    event.waitUntil(syncPendingReminderNotifications());
  }
});

self.addEventListener('periodicsync', (event) => {
  if (event.tag === 'reminder-sync') {
    event.waitUntil(syncPendingReminderNotifications());
  }
});

self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);

  // Skip non-GET requests
  if (request.method !== 'GET') return;

  // Never intercept Next.js build/runtime assets.
  if (url.pathname.startsWith('/_next/')) return;

  // Never intercept App Router RSC payload requests.
  if (url.searchParams.has('_rsc') || request.headers.get('RSC')) return;

  // Skip API calls - let them go through normally
  if (request.url.includes('/api/')) return;

  event.respondWith((async () => {
    const cached = await caches.match(request);

    try {
      const response = await fetch(request);
      if (response.ok) {
        const clone = response.clone();
        caches.open(CACHE_NAME).then((cache) => {
          cache.put(request, clone);
        });
      }
      return response;
    } catch {
      if (cached) {
        return cached;
      }
      if (request.mode === 'navigate') {
        return (await caches.match(url.pathname)) || (await caches.match('/dashboard')) || Response.error();
      }
      return Response.error();
    }
  })());
});

self.addEventListener('push', (event) => {
  let data = { title: 'Sahaayak Seva', body: 'You have a notification', url: '/' };
  try {
    if (event.data) {
      data = Object.assign(data, event.data.json());
    }
  } catch (e) {
    // fallback to defaults
  }
  event.waitUntil(
    self.registration.showNotification(data.title, {
      body: data.body,
      icon: '/icons/logo-namaste.png',
      badge: '/icons/logo-namaste.png',
      data: { url: data.url || '/' },
    })
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const targetUrl = (event.notification.data && event.notification.data.url) || '/reports';
  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        if ('focus' in client) {
          client.navigate(targetUrl);
          return client.focus();
        }
      }
      if (clients.openWindow) {
        return clients.openWindow(targetUrl);
      }
      return undefined;
    })
  );
});


