'use client';

import Image from 'next/image';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from '@/lib/i18n';

// Core navigation — patient-centric workflow
const navItems = [
  { href: '/dashboard', key: 'nav.dashboard', icon: '📊' },
  { href: '/chat', key: 'nav.chat', icon: '💬' },
  // --- Field Work (patient-centric) ---
  { href: '/patients', key: 'nav.patients', icon: '🏥', section: 'nav.section_field_data' },
  { href: '/prescription', key: 'nav.prescription', icon: '💊' },
  { href: '/scanner', key: 'nav.scanner', icon: '📄' },
  { href: '/reports', key: 'nav.reports', icon: '📋' },
  { href: '/tasks', key: 'nav.tasks', icon: '✅' },
  // --- Resources ---
  { href: '/nutrition', key: 'nav.nutrition', icon: '🥗', section: 'nav.section_resources' },
  { href: '/audit', key: 'nav.audit', icon: '🔍' },
  { href: '/settings', key: 'nav.settings', icon: '⚙️' },
] as const;

// Experimental / admin-only workflows — hidden by default
// Enable via NEXT_PUBLIC_SHOW_EXPERIMENTAL=true to see /transcribe, /field-form, /survey, /feedback
const experimentalItems = [
  { href: '/transcribe', key: 'nav.transcribe', icon: '🎙️' },
  { href: '/field-form', key: 'nav.field_form', icon: '📋' },
  { href: '/survey', key: 'nav.survey', icon: '📝' },
  { href: '/email', key: 'nav.email', icon: '📧' },
] as const;

export default function Sidebar({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
  const pathname = usePathname();
  const { t } = useTranslation();

  // Show experimental workflows only when feature flag is enabled
  const showExperimental = process.env.NEXT_PUBLIC_SHOW_EXPERIMENTAL === 'true';
  const allItems = showExperimental ? [...navItems, ...experimentalItems] : navItems;

  return (
    <>
      {isOpen && (
        <div className="fixed inset-0 bg-black/50 z-40 md:hidden" onClick={onClose} aria-hidden="true" />
      )}
      <aside
        className={`fixed top-0 left-0 h-full w-64 bg-white dark:bg-gray-900 shadow-xl z-50 transform transition-transform duration-300
          ${isOpen ? 'translate-x-0' : '-translate-x-full'} md:translate-x-0 md:static md:z-auto`}
        role="navigation"
        aria-label={t('app.name') + ' navigation'}
      >
        <div className="border-b bg-gradient-to-r from-seva-600 to-seva-700 p-4">
          <Link href="/dashboard" className="flex items-center gap-3 rounded-2xl bg-white/10 px-3 py-3 backdrop-blur-sm" onClick={onClose}>
            <div className="flex h-16 w-16 flex-shrink-0 items-center justify-center rounded-2xl bg-white shadow-[0_10px_30px_rgba(255,255,255,0.22)] ring-2 ring-amber-200/80">
              <Image src="/icons/logo-namaste.png" alt="" width={52} height={52} className="h-[52px] w-[52px] rounded-2xl object-contain" />
            </div>
            <div className="min-w-0">
              <h1 className="text-lg font-bold text-white leading-tight">{t('app.name')}</h1>
              <p className="mt-1 text-xs font-medium text-seva-50/95">{t('app.tagline')}</p>
            </div>
          </Link>
        </div>

        <nav className="p-3 space-y-1 overflow-y-auto h-[calc(100%-80px)] scrollbar-thin">
          {allItems.map((item) => {
            const isActive = pathname === item.href;
            return (
              <div key={item.href}>
                {'section' in item && item.section && (
                  <div className="px-3 pt-4 pb-1">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-gray-400">{t(item.section)}</span>
                  </div>
                )}
                <Link
                  href={item.href}
                  onClick={onClose}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors
                    ${isActive
                      ? 'bg-seva-50 text-seva-700 border-l-4 border-seva-500 dark:bg-seva-900/30 dark:text-seva-300'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-gray-100'
                    }`}
                >
                  <span className="text-lg">{item.icon}</span>
                  <span>{t(item.key)}</span>
                </Link>
              </div>
            );
          })}
        </nav>
      </aside>
    </>
  );
}


