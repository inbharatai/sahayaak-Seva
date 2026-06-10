'use client';

import { useEffect, useState } from 'react';
import { isApiMisconfigured, apiMisconfiguredMessage, getApiBaseUrl } from '@/lib/api';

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

const API_BASE = resolveApiBase(process.env.NEXT_PUBLIC_API_URL || '');
const MAX_ATTEMPTS = 4;
const POLL_INTERVAL_MS = 3000;

/**
 * Non-blocking backend health monitor.
 * Renders children immediately — no loading gate.
 *
 * - In production, a misconfigured API URL (missing or localhost) shows
 *   a clear configuration error banner.
 * - If the backend fails all health checks, shows a dismissible warning.
 */
export default function BackendWakeUp({ children }: { children: React.ReactNode }) {
  const [backendDown, setBackendDown] = useState(false);
  const [dismissed, setDismissed] = useState(false);

  // In dev mode with no NEXT_PUBLIC_API_URL, skip the health check —
  // the backend is expected to be on localhost.
  const isDev = typeof window !== 'undefined' &&
    (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1');
  const skipHealthCheck = isDev && (!process.env.NEXT_PUBLIC_API_URL || API_BASE.includes('localhost'));

  useEffect(() => {
    // Don't ping if misconfigured — handled in render below
    if (isApiMisconfigured) return;
    if (skipHealthCheck) return;

    let cancelled = false;

    async function ping() {
      for (let i = 0; i < MAX_ATTEMPTS; i++) {
        if (cancelled) return;
        try {
          const res = await fetch(`${API_BASE}/api/health`, { signal: AbortSignal.timeout(4000) });
          if (res.ok) return; // backend healthy — no banner needed
        } catch {
          // keep trying
        }
        if (i < MAX_ATTEMPTS - 1) {
          await new Promise(r => setTimeout(r, POLL_INTERVAL_MS));
        }
      }
      // All attempts failed — show non-blocking warning banner
      if (!cancelled) setBackendDown(true);
    }

    ping();
    return () => { cancelled = true; };
  }, [skipHealthCheck]);

  // Configuration error takes priority — no point pinging a bad URL
  if (isApiMisconfigured) {
    return (
      <>
        {children}
        <div className="fixed bottom-4 left-1/2 -translate-x-1/2 z-50 max-w-md rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800 shadow-lg">
          <p className="font-medium">⚠️ Configuration Error</p>
          <p className="mt-1">{apiMisconfiguredMessage}</p>
          <p className="mt-1 text-xs text-red-600">
            Current API URL: <code className="bg-red-100 px-1 rounded">{getApiBaseUrl() || '(empty)'}</code>
          </p>
        </div>
      </>
    );
  }

  return (
    <>
      {children}
      {backendDown && !dismissed && (
        <div className="fixed bottom-4 left-1/2 -translate-x-1/2 z-50 flex items-center gap-3 rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-sm text-amber-800 shadow-md">
          <span>⚠️ Server unreachable — some features may not respond.</span>
          <button
            onClick={() => setDismissed(true)}
            className="ml-1 text-amber-600 hover:text-amber-900 font-medium"
            aria-label="Dismiss"
          >
            ✕
          </button>
        </div>
      )}
    </>
  );
}