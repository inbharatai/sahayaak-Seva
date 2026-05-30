'use client';

import Image from 'next/image';
import { useEffect, useState } from 'react';

type BeforeInstallPromptEvent = Event & {
  prompt(): Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
};

const DISMISS_KEY = 'sahaayak-pwa-install-dismissed';
const LEGACY_DISMISS_KEY = 'rhcf-pwa-install-dismissed';

function isIOS(): boolean {
  if (typeof navigator === 'undefined') return false;
  return /iphone|ipad|ipod/i.test(navigator.userAgent) && !(window as unknown as Record<string, unknown>).MSStream;
}

function isInStandaloneMode(): boolean {
  if (typeof window === 'undefined') return false;
  return (
    window.matchMedia('(display-mode: standalone)').matches ||
    Boolean((navigator as unknown as Record<string, unknown>).standalone)
  );
}

export default function InstallPrompt() {
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [showAndroid, setShowAndroid] = useState(false);
  const [showIOS, setShowIOS] = useState(false);
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    // Already installed or previously dismissed — don't show
    if (isInStandaloneMode()) return;
    try {
      if (localStorage.getItem(DISMISS_KEY) || localStorage.getItem(LEGACY_DISMISS_KEY)) return;
    } catch {
      return;
    }

    // iOS Safari — beforeinstallprompt never fires, show manual instructions
    if (isIOS()) {
      setShowIOS(true);
      return;
    }

    // Android / Chrome — capture the native prompt
    const handler = (e: Event) => {
      e.preventDefault();
      setDeferredPrompt(e as BeforeInstallPromptEvent);
      setShowAndroid(true);
    };
    window.addEventListener('beforeinstallprompt', handler);
    return () => window.removeEventListener('beforeinstallprompt', handler);
  }, []);

  if (dismissed || (!showAndroid && !showIOS)) return null;

  function handleDismiss() {
    try {
      localStorage.setItem(DISMISS_KEY, '1');
      localStorage.removeItem(LEGACY_DISMISS_KEY);
    } catch { /* ignore */ }
    setDismissed(true);
  }

  async function handleInstall() {
    if (!deferredPrompt) return;
    await deferredPrompt.prompt();
    const { outcome } = await deferredPrompt.userChoice;
    if (outcome === 'accepted') setDismissed(true);
    setDeferredPrompt(null);
    setShowAndroid(false);
  }

  return (
    <div className="fixed bottom-0 left-0 right-0 z-50 p-3 pb-safe print:hidden">
      <div className="max-w-lg mx-auto bg-white dark:bg-gray-900 rounded-2xl shadow-2xl border border-gray-200 dark:border-gray-700 p-4 flex items-start gap-3">
        <Image
          src="/icons/logo-namaste.png"
          alt="Sahaayak Seva"
          width={48}
          height={48}
          className="w-12 h-12 rounded-xl flex-shrink-0 object-contain"
        />
        <div className="flex-1 min-w-0">
          <p className="font-semibold text-gray-900 dark:text-gray-100 text-sm leading-tight">
            Install Sahaayak Seva
          </p>

          {showAndroid && (
            <>
              <p className="text-gray-500 dark:text-gray-400 text-xs mt-1 leading-relaxed">
                Add to your home screen for fast access, offline support, and a full-screen experience.
              </p>
              <button
                onClick={handleInstall}
                className="mt-2.5 px-4 py-1.5 bg-seva-600 text-white rounded-lg text-xs font-semibold hover:bg-seva-700 active:scale-95 transition-transform"
              >
                📲 Install App
              </button>
            </>
          )}

          {showIOS && (
            <p className="text-gray-500 dark:text-gray-400 text-xs mt-1 leading-relaxed">
              In Safari, tap the{' '}
              <span className="font-semibold text-gray-700 dark:text-gray-300">Share ⬆</span> icon
              at the bottom, then choose{' '}
              <span className="font-semibold text-gray-700 dark:text-gray-300">&ldquo;Add to Home Screen&rdquo;</span>.
            </p>
          )}
        </div>

        <button
          onClick={handleDismiss}
          className="flex-shrink-0 p-1.5 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          aria-label="Dismiss install prompt"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
    </div>
  );
}


