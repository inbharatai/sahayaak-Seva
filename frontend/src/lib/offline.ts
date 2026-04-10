const OFFLINE_QUEUE_KEY = 'sahaayak_seva_offline_queue';
const OFFLINE_CACHE_KEY = 'sahaayak_seva_cache';
const MAX_QUEUE_SIZE = 200;
const CACHE_TTL_MS = 24 * 60 * 60 * 1000; // 24 hours

export interface OfflineItem {
  id: string;
  endpoint: string;
  method: string;
  payload: Record<string, unknown>;
  timestamp: number;
}

export function isOnline(): boolean {
  return typeof navigator !== 'undefined' ? navigator.onLine : true;
}

export function addToOfflineQueue(endpoint: string, method: string, payload: Record<string, unknown>) {
  const queue = getOfflineQueue();
  // Enforce queue size limit to prevent localStorage exhaustion
  if (queue.length >= MAX_QUEUE_SIZE) {
    queue.shift(); // drop oldest item
  }
  queue.push({
    id: `${Date.now()}_${Math.random().toString(36).slice(2, 9)}`,
    endpoint,
    method,
    payload,
    timestamp: Date.now(),
  });
  try {
    localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify(queue));
  } catch {
    // localStorage quota exceeded — clear stale items and retry
    const trimmed = queue.slice(-50);
    localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify(trimmed));
  }
}

export function getOfflineQueue(): OfflineItem[] {
  if (typeof localStorage === 'undefined') return [];
  const data = localStorage.getItem(OFFLINE_QUEUE_KEY);
  return data ? JSON.parse(data) : [];
}

export function clearOfflineQueue() {
  localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify([]));
}

export function cacheData(key: string, data: unknown) {
  const cache = getCacheStore();
  cache[key] = { data, timestamp: Date.now() };
  localStorage.setItem(OFFLINE_CACHE_KEY, JSON.stringify(cache));
}

export function getCachedData(key: string): unknown | null {
  const cache = getCacheStore();
  const entry = cache[key];
  if (!entry) return null;
  // Expire stale cache entries
  if (Date.now() - entry.timestamp > CACHE_TTL_MS) {
    delete cache[key];
    localStorage.setItem(OFFLINE_CACHE_KEY, JSON.stringify(cache));
    return null;
  }
  return entry.data;
}

function getCacheStore(): Record<string, { data: unknown; timestamp: number }> {
  if (typeof localStorage === 'undefined') return {};
  const data = localStorage.getItem(OFFLINE_CACHE_KEY);
  return data ? JSON.parse(data) : {};
}

export async function syncOfflineData(apiBase: string): Promise<{synced: number; failed: number}> {
  const queue = getOfflineQueue();
  if (queue.length === 0) return { synced: 0, failed: 0 };

  let synced = 0;
  let failed = 0;
  const pending: OfflineItem[] = [];

  for (const item of queue) {
    try {
      const res = await fetch(`${apiBase}${item.endpoint}`, {
        method: item.method,
        headers: {
          'Content-Type': 'application/json',
          ...(process.env.NEXT_PUBLIC_API_KEY ? { 'x-api-key': process.env.NEXT_PUBLIC_API_KEY } : {}),
        },
        body: JSON.stringify(item.payload),
      });
      if (res.ok) {
        synced++;
      } else {
        failed++;
        pending.push(item);
      }
    } catch (e) {
      console.error('Offline sync item failed:', item.endpoint, e);
      failed++;
      pending.push(item);
    }
  }

  localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify(pending));

  return { synced, failed };
}
