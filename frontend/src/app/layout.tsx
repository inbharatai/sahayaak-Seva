'use client';

import { useState } from 'react';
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
import './globals.css';

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const pathname = usePathname();
  const isLanding = pathname === '/';

  return (
    <html lang="en">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1" />
        <meta name="theme-color" content="#388e3c" />
        <link rel="manifest" href="/manifest.json" />
        <link rel="icon" href="/favicon.ico" sizes="48x48" />
        <link rel="icon" href="/icons/logo-192.png" type="image/png" sizes="192x192" />
        <link rel="apple-touch-icon" href="/icons/logo-180.png" />
        <title>RHCF Seva</title>
        <meta name="description" content="AI-powered platform for Community Health Workers" />
      </head>
      <body className="bg-gray-50 min-h-screen">
        <a href="#main-content" className="sr-only focus:not-sr-only focus:absolute focus:z-[100] focus:top-2 focus:left-2 focus:px-4 focus:py-2 focus:bg-seva-600 focus:text-white focus:rounded-lg focus:text-sm focus:font-medium">
          Skip to main content
        </a>
        <I18nProvider>
          <BackendWakeUp>
          <AuthProvider>
            <ServiceWorkerRegistrar />
            <ReminderNotifier />
            <NotificationProvider />
            <AuthGate>
              {isLanding ? (
                <main id="main-content">{children}</main>
              ) : (
                <div className="flex h-screen-safe overflow-hidden">
                  <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
                  <div className="flex-1 flex flex-col overflow-hidden">
                    <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} />
                    <main id="main-content" className="flex-1 overflow-y-auto p-4 md:p-6 pb-safe" role="main">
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
