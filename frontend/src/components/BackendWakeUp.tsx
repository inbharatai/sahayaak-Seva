'use client';

import { useEffect, useState } from 'react';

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
const MAX_ATTEMPTS = 4;
const POLL_INTERVAL_MS = 3000;
// Skip health check if API base is localhost/dev — backend is always warm in production
const SKIP_HEALTH_CHECK = API_BASE.includes('localhost') || API_BASE.includes('127.0.0.1');

/**
 * Non-blocking backend health monitor.
 * Renders children immediately — no loading gate.
 * If backend fails all health checks, shows a small dismissible banner.
 */
export default function BackendWakeUp({ children }: { children: React.ReactNode }) {
  const [backendDown, setBackendDown] = useState(false);
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    if (SKIP_HEALTH_CHECK) return;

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
  }, []);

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
