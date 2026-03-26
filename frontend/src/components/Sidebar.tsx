'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useTranslation } from '@/lib/i18n';

const navItems = [
  { href: '/dashboard', key: 'nav.dashboard', icon: '📊' },
  { href: '/chat', key: 'nav.chat', icon: '💬' },
  { href: '/children', key: 'nav.children', icon: '👶' },
  { href: '/mothers', key: 'nav.mothers', icon: '🤰' },
  { href: '/nutrition', key: 'nav.nutrition', icon: '🥗' },
  { href: '/schemes', key: 'nav.schemes', icon: '🏛️' },
  { href: '/news', key: 'nav.updates', icon: '📰' },
  { href: '/scanner', key: 'nav.scanner', icon: '📄' },
  { href: '/reports', key: 'nav.reports', icon: '📋' },
  { href: '/tasks', key: 'nav.tasks', icon: '✅' },
  { href: '/email', key: 'nav.email', icon: '📧' },
  { href: '/settings', key: 'nav.settings', icon: '⚙️' },
];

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
          <Link href="/dashboard" className="block" onClick={onClose}>
            <h1 className="text-xl font-bold text-white">🙏 {t('app.name')}</h1>
            <p className="text-seva-100 text-xs mt-1">{t('app.tagline')}</p>
          </Link>
        </div>

        <nav className="p-3 space-y-1 overflow-y-auto h-[calc(100%-80px)] scrollbar-thin">
          {navItems.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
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
            );
          })}
        </nav>
      </aside>
    </>
  );
}
