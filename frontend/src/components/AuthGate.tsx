'use client';

import { useEffect } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { useAuth } from './AuthProvider';
import { useTranslation } from '@/lib/i18n';

const PUBLIC_PATHS = new Set(['/', '/auth']);
const ALLOW_DEMO_MODE = process.env.NEXT_PUBLIC_ALLOW_DEMO_MODE === 'true';

export default function AuthGate({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, configured } = useAuth();
  const { t } = useTranslation();
  const isPublic = PUBLIC_PATHS.has(pathname);

  // Demo mode always bypasses auth — regardless of whether Supabase is configured
  if (ALLOW_DEMO_MODE) {
    return <>{children}</>;
  }

  useEffect(() => {
    // When Supabase is not configured, operate in open/demo mode — skip auth redirects
    if (!configured) return;
    if (loading) return;

    if (!user && !isPublic) {
      router.replace(`/auth?next=${encodeURIComponent(pathname)}`);
      return;
    }

    if (user && pathname === '/auth') {
      router.replace('/dashboard');
    }
  }, [configured, isPublic, loading, pathname, router, user]);

  // When Supabase is not configured, bypass auth entirely (demo / local-dev mode)
  if (!configured) {
    if (ALLOW_DEMO_MODE) {
      return <>{children}</>;
    }
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
        <div className="max-w-md rounded-xl border bg-white p-5 text-center">
          <h2 className="text-lg font-semibold text-gray-900">Auth Configuration Required</h2>
          <p className="mt-2 text-sm text-gray-600">
            Supabase is not configured. Set authentication env vars or explicitly enable demo mode.
          </p>
        </div>
      </div>
    );
  }

  if (loading && !isPublic) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="animate-spin w-10 h-10 border-4 border-seva-500 border-t-transparent rounded-full mx-auto" />
          <p className="mt-3 text-sm text-gray-500">{t('common.checking_session')}</p>
        </div>
      </div>
    );
  }

  if (!loading && !user && !isPublic) {
    return null;
  }

  return <>{children}</>;
}
