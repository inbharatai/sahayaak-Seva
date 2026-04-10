'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from '@/lib/i18n';

const navItems = [
  { href: '/dashboard', key: 'nav.dashboard', icon: '📊' },
  { href: '/chat', key: 'nav.chat', icon: '💬' },
  // --- NGO Workflows ---
  { href: '/transcribe', key: 'nav.transcribe', icon: '🎙️', section: 'nav.section_workflows' },
  { href: '/field-form', key: 'nav.field_form', icon: '📋' },
  { href: '/survey', key: 'nav.survey', icon: '📝' },
  { href: '/prescription', key: 'nav.prescription', icon: '💊' },
  { href: '/scanner', key: 'nav.scanner', icon: '📄' },
  // --- Field Data ---
  { href: '/patients', key: 'nav.patients', icon: '🏥', section: 'nav.section_field_data' },
  { href: '/reports', key: 'nav.reports', icon: '📋' },
  { href: '/tasks', key: 'nav.tasks', icon: '✅' },
  // --- Resources ---
  { href: '/nutrition', key: 'nav.nutrition', icon: '🥗', section: 'nav.section_resources' },
  { href: '/email', key: 'nav.email', icon: '📧' },
  { href: '/audit', key: 'nav.audit', icon: '🔍' },
  { href: '/settings', key: 'nav.settings', icon: '⚙️' },
] as const;

export default function Sidebar({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
  const pathname = usePathname();
  const { t } = useTranslation();

  return (
    <>
      {isOpen && (
        <div className="fixed inset-0 bg-black/50 z-40 md:hidden" onClick={onClose} aria-hidden="true" />
      )}
      <aside
        className={`fixed top-0 left-0 h-full w-64 bg-white shadow-xl z-50 transform transition-transform duration-300 
          ${isOpen ? 'translate-x-0' : '-translate-x-full'} md:translate-x-0 md:static md:z-auto`}
        role="navigation"
        aria-label={t('app.name') + ' navigation'}
      >
        <div className="p-4 border-b bg-gradient-to-r from-seva-600 to-seva-700">
          <Link href="/dashboard" className="flex items-center gap-3" onClick={onClose}>
            <img src="/icons/logo-192.png" alt="" width={36} height={36} className="rounded-lg flex-shrink-0" />
            <div>
              <h1 className="text-lg font-bold text-white leading-tight">{t('app.name')}</h1>
              <p className="text-seva-100 text-xs mt-0.5">{t('app.tagline')}</p>
            </div>
          </Link>
        </div>

        <nav className="p-3 space-y-1 overflow-y-auto h-[calc(100%-80px)] scrollbar-thin">
          {navItems.map((item) => {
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
                      ? 'bg-seva-50 text-seva-700 border-l-4 border-seva-500'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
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
