'use client';

import { useState, useEffect, useRef } from 'react';
import { usePathname } from 'next/navigation';
import Sidebar from '@/components/Sidebar';
import Header from '@/components/Header';
import ServiceWorkerRegistrar from '@/components/ServiceWorker';
import { AuthProvider } from '@/components/AuthProvider';
import AuthGate from '@/components/AuthGate';
import ReminderNotifier from '@/components/ReminderNotifier';
import NotificationProvider from '@/components/NotificationProvider';
import BackendWakeUp from '@/components/BackendWakeUp';
import { I18nProvider } from '@/lib/i18n';
import InstallPrompt from '@/components/InstallPrompt';
import './globals.css';

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const pathname = usePathname();
  const isLanding = pathname === '/';
  const mainRef = useRef<HTMLElement>(null);

  useEffect(() => {
    mainRef.current?.scrollTo(0, 0);
  }, [pathname]);

  return (
    <html lang="en">
      <head>
        {/* eslint-disable-next-line @next/next/no-sync-scripts */}
        <script dangerouslySetInnerHTML={{ __html: `(function(){try{var t=localStorage.getItem('sahaayak-theme');if(t===null){var legacy=localStorage.getItem('rhcf-theme');if(legacy!==null){t=legacy;localStorage.setItem('sahaayak-theme',legacy);}}if(t==='dark'||(t===null&&window.matchMedia('(prefers-color-scheme:dark)').matches)){document.documentElement.classList.add('dark');}}catch(e){}})();` }} />
        <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5, viewport-fit=cover" />
        <meta name="theme-color" content="#388e3c" />
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
        <meta name="apple-mobile-web-app-title" content="Sahaayak Seva" />
        <meta name="mobile-web-app-capable" content="yes" />
        <link rel="manifest" href="/manifest.json" />
        <link rel="icon" href="/favicon.ico" sizes="48x48" />
        <link rel="icon" href="/icons/icon-192.svg" type="image/svg+xml" sizes="192x192" />
        <link rel="apple-touch-icon" href="/icons/logo-180.png" />
        <title>Sahaayak Seva</title>
        <meta name="description" content="AI-powered platform for Community Health Workers" />
      </head>
      <body className={`bg-gray-50 dark:bg-gray-950 ${isLanding ? 'min-h-screen' : 'h-screen-safe overflow-hidden'}`}>
        <a href="#main-content" className="sr-only focus:not-sr-only focus:absolute focus:z-[100] focus:top-2 focus:left-2 focus:px-4 focus:py-2 focus:bg-seva-600 focus:text-white focus:rounded-lg focus:text-sm focus:font-medium">
          Skip to main content
        </a>
        <I18nProvider>
          <BackendWakeUp>
          <AuthProvider>
            <ServiceWorkerRegistrar />
            <ReminderNotifier />
            <NotificationProvider />
            <InstallPrompt />
            <AuthGate>
              {isLanding ? (
                <main id="main-content">{children}</main>
              ) : (
                <div className="flex h-full overflow-hidden">
                  <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
                  <div className="flex-1 flex flex-col overflow-hidden">
                    <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} />
                    <main ref={mainRef} id="main-content" className="flex-1 overflow-y-auto p-4 md:p-6 pb-safe" role="main">
                      {children}
                    </main>
                  </div>
                </div>
              )}
            </AuthGate>
          </AuthProvider>
          </BackendWakeUp>
        </I18nProvider>
      </body>
    </html>
  );
}

